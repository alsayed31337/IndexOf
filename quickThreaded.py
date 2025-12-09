import requests
import re
import os
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
import threading
import queue
import time
import mimetypes
import threading
import queue
import time
import concurrent.futures

# fileConditions 
# (\/.*|[a-zA-Z]:\\(?:([^<>:"\/\\|?*]*[^<>:"\/\\|?*.]\\|..\\)*([^<>:"\/\\|?*]*[^<>:"\/\\|?*.]\\?|..\\))?)

def apache2_Index_Of(content):
    directories = re.findall(r"alt=\"\[DIR\]\"></td><td><a href=\"(.*)/\">", content)
    images = re.findall(r"alt=\"\[IMG\]\"></td><td><a href=\"(.*)\.(\w+)\">", content, re.IGNORECASE)
    for index in range(0, len(images)):
        images[index] = ".".join(images[index])
    return {"DIR": directories, "IMG": images}

def fileTypeByExt(filename):
    ext = filename.split(".")[-1].lower()
    if ext in ["jpg", "png"]:
        return "IMAGE"
    elif ext in ["mp4"]:
        return "VIDEO"
    elif ext in ["mp3"]:
        return "AUDIO"
    return "UNKOWN"

def get_urls_and_names(base_url, target_types=None, max_workers=10):
    """Crawls a website with concurrent.futures, prioritizing files and index pages.

    Args:
        base_url: The starting URL.
        target_types: A list of MIME types to target. If None, crawls index pages.
        max_workers: The maximum number of concurrent workers.

    Returns:
        A list of dictionaries containing URL information.
    """

    base_url_protocol, base_url_domain, _, _, _, _ = urlparse(base_url)
    visited_urls = set()
    all_urls = []
    url_queue = queue.Queue()
    url_queue.put(base_url)
    lock = threading.Lock()

    def fetch_head(url):
        """Fetches HEAD of a URL and returns the response or None on error."""
        try:
            resp = requests.head(url, timeout=5, allow_redirects=True)  # Shorter timeout for HEAD
            resp.raise_for_status()
            return resp
        except requests.exceptions.RequestException:
            return None

    def fetch_url(url):
        """Fetches GET of a URL and returns the response or None on error."""
        try:
            resp = requests.get(url, stream=True, timeout=10)
            resp.raise_for_status()
            return resp
        except requests.exceptions.RequestException as e:
            with lock:
                print(f"Error fetching {url}: {e}")
            return None

    def process_url(url):
        with lock:
            if url in visited_urls:
                return
            visited_urls.add(url)

        head_resp = fetch_head(url)
        if head_resp:
            _, _, path, _, _, _ = urlparse(url)
            filename = path.split("/")[-1]
            content_type = head_resp.headers.get('Content-Type', '').split(';')[0]

            if target_types:  # If target types are provided
                if content_type in target_types:
                    with lock:
                        all_urls.append({"url": url, "content": filename, "type": content_type})
                    return  # Stop crawling if it's a targeted file type
            else:  # If no target types are provided, return all file types except HTML
                if content_type and "text/html" not in content_type: #return all except html
                    with lock:
                        all_urls.append({"url": url, "content": filename, "type": content_type})
                    return  # Stop crawling if it's a file
        
        resp = fetch_url(url) #if not a file, proceed with full GET request
        if resp is None:
            return

        if target_types is None and "Index of /" not in resp.text:
            return
        elif target_types is not None and "Index of /" not in resp.text:
            return

        soup = BeautifulSoup(resp.content, "html.parser")
        link_elements = soup.select("a[href]")

        for link_element in link_elements:
            link_href = link_element.attrs.get('href')
            link_content = link_element.contents[0] if link_element.contents else None

            if (link_href in ["?C=N;O=D", "?C=M;O=A", "?C=S;O=A", "?C=D;O=A"] and
                    link_content in ["Name", "Last modified", "Size", "Description"]):
                continue

            full_url = urljoin(url, link_href)
            parsed_full_url = urlparse(full_url)

            print(all_urls)

            parsedUrl = urlparse(base_url)

            if parsed_full_url.netloc == parsedUrl.netloc:
                with lock:
                    all_urls.append({"url": full_url, "content": link_content, "type": "index"})
                    url_queue.put(full_url)
            else:
                with lock:
                    all_urls.append({"url": full_url, "content": parsedUrl.path.split("/")[-1], "type": "external"})

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = []
        while True:
            try:
                url = url_queue.get(timeout=1.0)
                future = executor.submit(process_url, url)
                futures.append(future)
            except queue.Empty:
                if url_queue.empty() and all(f.done() for f in futures):
                    break
                continue

    concurrent.futures.wait(futures)
    return all_urls

def main():
    baseUrl = input("Index Of Url (Of DCIM): ")

    # isFull = input("Full Search [Y]")
    # isFull = "Y"
    # isFull = False if isFull == "N" or isFull == "n" else True

    urls = get_urls_and_names(baseUrl, None)
    
    # testedPaths = []
    
    for url in urls:
        print(url)
        # _, _, path, _, _, _ = urlparse(url)
        # if path in testedPaths:
        #     continue
        # testedPaths.append(path)


    exit()
    content = apache2_Index_Of(resp.text)
    for image in content["IMG"]:
        if os.path.isfile(f"Downloads/{domain}/{path}/{image}"):
                continue
        print(image)
        resp = requests.get(f"{baseUrl}/{image}")
        f = open(f"Downloads/{domain}/{path}/{image}", "wb")
        f.write(resp.content)
        f.close()
    
    for directory in content["DIR"]:
        resp = requests.get(f"{baseUrl}/{directory}/")
        newContent = apache2_Index_Of(resp.text)
        if not os.path.isdir(f"Downloads/{domain}/{path}/{directory}/"):
            os.makedirs(f"Downloads/{domain}/{path}/{directory}/")
        for image in newContent["IMG"]:
            print(directory, image)
            if os.path.isfile(f"Downloads/{domain}/{path}/{directory}/{image}"):
                continue
            resp = requests.get(f"{baseUrl}/{directory}/{image}")
            f = open(f"Downloads/{domain}/{path}/{directory}/{image}", "wb")
            f.write(resp.content)
            f.close()
    
        


if __name__ == "__main__":
    main()