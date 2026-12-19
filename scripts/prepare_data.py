"""Restore only the verified public IBM sample when a clean checkout lacks the original."""
import hashlib
import requests

from src.data_validation import RAW, main

URL = "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/d5371f5d83a446ad5673cbcca3b814b926491f8a/data/Telco-Customer-Churn.csv"
SHA = "88be4b93fbe0cc83421af1c503794c97c342eca914c1576db7c276e61d61358a"


def restore(path):
    if path.exists():
        data = path.read_bytes()
    else:
        response = requests.get(URL, timeout=45)
        response.raise_for_status()
        data = response.content.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("Unexpected raw snapshot. No data written.")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(data)


if __name__ == "__main__":
    restore(RAW)
    main()

