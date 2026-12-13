import requests


def search(url, query):
    response = requests.get(url, params={"q": query}, timeout=5, allow_redirects=False)
    response.raise_for_status()
    return response.json()
