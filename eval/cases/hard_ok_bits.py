def summarize(mask, defaults, overrides):
    settings = defaults | overrides
    if (count := mask.bit_count()) > 2:
        settings["busy"] = True
    return count, settings
