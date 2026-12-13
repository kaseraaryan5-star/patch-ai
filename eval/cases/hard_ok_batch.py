from itertools import batched


def group_tags(tags):
    cleaned = (tag.removeprefix("#") for tag in tags)
    return [list(group) for group in batched(cleaned, 3)]
