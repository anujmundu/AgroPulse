import json

with open('../data/pmkisan_anugul.json') as f:
    data = json.load(f)

chunk_size = 1000
for i in range(0, len(data), chunk_size):
    chunk = data[i:i+chunk_size]
    with open(f'../data/pmkisan_chunk_{i//chunk_size}.json', 'w') as out:
        json.dump(chunk, out)
