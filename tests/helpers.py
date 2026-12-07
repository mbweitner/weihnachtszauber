def upload(client, names, data=b"ID3fake"):
    files = [("files", (n, data, "audio/mpeg")) for n in names]
    return client.post("/sounds/import", files=files, follow_redirects=False)
