from flask import Flask, request, jsonify, render_template
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import socket
import ipaddress

app = Flask(__name__)

def valid_url(url):
    try:
        parsed = urlparse(url)

        if parsed.scheme not in ["http", "https"]:
            return False

        if not parsed.hostname:
            return False

        addresses = socket.getaddrinfo(
            parsed.hostname, None
        )

        return all(
            ipaddress.ip_address(item[4][0]).is_global
            for item in addresses
        )

    except Exception:
        return False


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/scan", methods=["POST"])
def scan():

    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()

    if not valid_url(url):
        return jsonify({
            "error": "Please enter a valid public website URL"
        }), 400

    try:
        page = requests.get(
            url,
            timeout=10,
            allow_redirects=False
        )

        page.raise_for_status()

        soup = BeautifulSoup(page.text, "html.parser")

        title = (
            soup.title.get_text(strip=True)
            if soup.title else "No title found"
        )

        links = []
        working = 0
        broken = 0

        for a in soup.find_all("a", href=True)[:50]:

            link = urljoin(url, a["href"])

            if not valid_url(link):
                status = "Skipped"

            else:
                try:
                    response = requests.get(
                        link,
                        timeout=8,
                        stream=True,
                        allow_redirects=False
                    )

                    status = (
                        "Working"
                        if response.status_code < 400
                        else "Broken"
                    )

                    response.close()

                except requests.RequestException:
                    status = "Broken"

            if status == "Working":
                working += 1
            elif status == "Broken":
                broken += 1

            links.append({
                "url": link,
                "status": status
            })

        return jsonify({
            "title": title,
            "total": len(links),
            "working": working,
            "broken": broken,
            "links": links
        })

    except requests.RequestException:
        return jsonify({
            "error": "Unable to access website"
        }), 400
import os

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

