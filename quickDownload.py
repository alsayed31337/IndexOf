import requests
import os
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin, unquote
import threading
import queue
import threading
import queue
import time
import concurrent.futures

requests_headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"}

def download_url(base_url, download_dir="Downloads", max_workers=10, target_types=None):
    """Downloads files and crawls index pages, saving files to structured directories.

    Args:
        base_url: The starting URL.
        download_dir: The base download directory.
        max_workers: The maximum number of concurrent downloads.
        target_types: A list of MIME types to target. If None, downloads all except HTML.
    """

    visited_urls = set()
    url_queue = queue.Queue()
    url_queue.put(base_url)
    lock = threading.Lock()

    def is_file_downloaded(url):
        """Checks if a file has already been downloaded."""
        parsed_url = urlparse(url)
        domain = parsed_url.netloc
        path = parsed_url.path.lstrip("/")
        filename = os.path.basename(path)
        if not filename:
            return False  # Not a file
        # file_dir = os.path.join(download_dir, domain, os.path.dirname(path))
        file_dir = os.path.join(download_dir, domain, os.path.basename(unquote(os.path.basename(path))))
        filepath = os.path.join(file_dir, filename)
        return os.path.exists(filepath)


    def process_url(url):
        with lock:
            if url in visited_urls:
                return
            visited_urls.add(url)


        if is_file_downloaded(url): #check if file is already downloaded
            with lock:
                print(f"File already downloaded: {url}")
            return



        try:
            resp = requests.get(url, stream=True, timeout=60, headers=requests_headers)
            resp.raise_for_status()
        except requests.exceptions.RequestException as e:
            with lock:
                print(f"Error fetching {url}: {e}")
            return

        content_type = resp.headers.get('Content-Type', '').split(';')[0]

        if target_types:
            if content_type in target_types:
                try:
                    parsed_url = urlparse(url)
                    domain = parsed_url.netloc
                    path = parsed_url.path.lstrip("/")
                    filename = os.path.basename(path)
                    if not filename:
                        filename = "downloaded_file"
                    file_dir = os.path.join(download_dir, domain, os.path.dirname(path))
                    os.makedirs(file_dir, exist_ok=True)
                    filepath = os.path.join(file_dir, filename)
                    

                    with open(filepath, 'wb') as f:
                        for chunk in resp.iter_content(chunk_size=8192):
                            f.write(chunk)
                    with lock:
                        print(f"Downloaded: {url} to {filepath}")
                except Exception as e:
                    with lock:
                        print(f"Error downloading {url}: {e}")
                return #stop crawling after download
        elif content_type and "text/html" not in content_type:
            try:
                parsed_url = urlparse(url)
                domain = parsed_url.netloc
                path = parsed_url.path.lstrip("/")
                # filename = os.path.basename(path)
                filename = os.path.basename(unquote(os.path.basename(path)))
                if not filename:
                    filename = "downloaded_file"
                file_dir = os.path.join(download_dir, domain, os.path.dirname(path))
                os.makedirs(file_dir, exist_ok=True)
                filepath = os.path.join(file_dir, filename)

                with open(filepath, 'wb') as f:
                    for chunk in resp.iter_content(chunk_size=8192):
                        f.write(chunk)
                with lock:
                    print(f"Downloaded: {url} to {filepath}")
            except Exception as e:
                with lock:
                    print(f"Error downloading {url}: {e}")
            return #stop crawling after download

        # Index page crawling (if not a target file)
        if target_types is None and "Index of /" not in resp.text:
            return
        elif target_types is not None and "Index of /" not in resp.text:
            return

        soup = BeautifulSoup(resp.content, "html.parser")
        link_elements = soup.select("a[href]")

        for link_element in link_elements:
            link_href = link_element.attrs.get('href')
            if not link_href:
                continue
            full_url = urljoin(url, link_href)

            if not is_file_downloaded(full_url): #check if file is already downloaded before adding it to the queue
                parsed_full_url = urlparse(full_url)
                if parsed_full_url.netloc == urlparse(base_url).netloc:
                    url_queue.put(full_url)

            parsed_full_url = urlparse(full_url)

            if parsed_full_url.netloc == urlparse(base_url).netloc:
                url_queue.put(full_url)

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

def main():
    baseUrl = input("Index Of Url (Of DCIM): ")
    download_url(baseUrl, download_dir="Downloads", max_workers=40)
    
    # if os.path.isfile(f"Downloads/{domain}/{path}/{image}"):
    #         continue

    # f = open(f"Downloads/{domain}/{path}/{image}", "wb")
    # f.write(resp.content)
    # f.close()

    # if not os.path.isdir(f"Downloads/{domain}/{path}/{directory}/"):
    #     os.makedirs(f"Downloads/{domain}/{path}/{directory}/")
        # if os.path.isfile(f"Downloads/{domain}/{path}/{directory}/{image}"):
        #     continue
        # f = open(f"Downloads/{domain}/{path}/{directory}/{image}", "wb")
        # f.write(resp.content)
        # f.close()
    
        


if __name__ == "__main__":
    main()