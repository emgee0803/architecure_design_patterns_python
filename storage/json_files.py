import json


def read_json(path):
    file = open(path, "r")
    rows = json.loads(file.read())
    file.close()
    return rows


def write_json(path, rows):
    out = open(path, "w")
    out.write(json.dumps(rows, indent=2))
    out.close()
