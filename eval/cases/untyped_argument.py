import requests


def fetch(url):
    return requests.get(url, retries=3)
