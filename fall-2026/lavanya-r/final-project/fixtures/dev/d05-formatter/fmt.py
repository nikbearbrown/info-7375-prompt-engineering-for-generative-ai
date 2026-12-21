import warnings


def shout(text, old_style=True):
    if old_style:
        warnings.warn("old_style will be removed in version 2.0; pass old_style=False",
                      DeprecationWarning, stacklevel=2)
    return text.upper()


print(shout("hello formatter"))
