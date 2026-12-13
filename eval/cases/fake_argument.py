import requests


def fetch(url: str):
    return requests.get(url, retries=3)
