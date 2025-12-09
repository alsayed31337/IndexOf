import requests
import re
import os
# fileConditions 
# (\/.*|[a-zA-Z]:\\(?:([^<>:"\/\\|?*]*[^<>:"\/\\|?*.]\\|..\\)*([^<>:"\/\\|?*]*[^<>:"\/\\|?*.]\\?|..\\))?)

def apache2_Index_Of(content):
    directories = re.findall(r"alt=\"\[DIR\]\"></td><td><a href=\"(.*)/\">", content)
    images = re.findall(r"alt=\"\[IMG\]\"></td><td><a href=\"(.*)\.(\w+)\">", content, re.IGNORECASE)
    for index in range(0, len(images)):
        images[index] = ".".join(images[index])
    return {"DIR": directories, "IMG": images}

def main():
    baseUrl = input("Index Of Url (Of DCIM): ")
    domain = baseUrl.split("://")[1].split("/")[0]
    path = baseUrl.split("://")[1].split("/")
    path.pop(0)
    path = "/".join(path)
    if not os.path.isdir(f"Downloads/{domain}/{path}/"):
        os.makedirs(f"Downloads/{domain}/{path}/")
    resp = requests.get(baseUrl)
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