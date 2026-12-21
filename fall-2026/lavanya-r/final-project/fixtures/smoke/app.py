import sys

path = sys.argv[sys.argv.index("--config") + 1]
with open(path) as f:  # the README never says to create this file
    print("loaded", f.read())
