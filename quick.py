import requests
import re
import os
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
from time import sleep
import mimetypes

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

def get_urls_and_names(base_url, target_types=None):
    """Crawls a website, prioritizing specific file types and index pages.

    Args:
        base_url: The starting URL.
        target_types: A list of MIME types to target (e.g., ["application/zip", "image/jpeg"]). If None, crawls index pages.

    Returns:
        A list of dictionaries, where each dictionary contains:
            - url: The URL of the page/file.
            - content: The content associated with a link (if applicable).
            - type: The MIME type of the resource, or "index" for index pages.
    """

    base_url_protocol, base_url_domain, _, _, _, _ = urlparse(base_url)
    visited_urls = set()
    all_urls = []

    def crawl(url):
        if url in visited_urls:
            return

        visited_urls.add(url)

        try:
            resp = requests.get(url, stream=True)  # Use stream for large files
            resp.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return
        print(url)
        content_type = resp.headers.get('Content-Type')
        if content_type:
            content_type = content_type.split(';')[0]  # Remove charset info
        
        if target_types and content_type in target_types:
            all_urls.append({"url": url, "content": None, "type": content_type})
            return  # Stop crawling further if it is a targeted file type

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

            if parsed_full_url.netloc == urlparse(base_url).netloc:
                all_urls.append({"url": full_url, "content": link_content, "type": "index"})
                crawl(full_url)
            else:
                all_urls.append({"url": full_url, "content": None, "type": "external"})

    crawl(base_url)
    return all_urls

def main():
    baseUrl = input("Index Of Url (Of DCIM): ")

    # isFull = input("Full Search [Y]")
    # isFull = "Y"
    # isFull = False if isFull == "N" or isFull == "n" else True

    urls = get_urls_and_names(baseUrl, {"image/jpeg"})
    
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