from scrapers.ktc_scraper import KTCScraper

PLAYERS = '[{"playerName":"Jahmyr Gibbs","playerID":1415},{"playerName":"A;B]","playerID":2}]'


def test_extracts_from_ktc_players_json_script():
    html = (
        '<body>\n    <script type="application/json" id="ktc-players">' + PLAYERS + '</script>\n'
        "<script>\n    var playersArray = JSON.parse(document.getElementById('ktc-players').textContent);\n"
        '    var oneQBPlayers = [{"playerName":"Other","playerID":9}];\n</script>'
    )
    players = KTCScraper.extract_players_array(html)
    assert [p["playerID"] for p in players] == [1415, 2]


def test_extracts_legacy_inline_players_array():
    html = "<script>var playersArray = " + PLAYERS + ";\nvar x = 1;</script>"
    assert [p["playerID"] for p in KTCScraper.extract_players_array(html)] == [1415, 2]


def test_missing_players_returns_empty():
    assert KTCScraper.extract_players_array("<html><body>nothing</body></html>") == []


ASYNC_PAGE = (
    "<script>\n    var playersVersion = '2611291630-397bf0d49a0647fa';\n    var playersArray = [];\n"
    "    var ktcPoolReady = ktcFetchPlayerPool('dynasty', playersVersion, null);\n</script>"
)


class _Resp:
    def __init__(self, text="", payload=None):
        self.text = text
        self._payload = payload

    def json(self):
        if self._payload is None:
            raise ValueError("not json")
        return self._payload


def test_player_pool_url_uses_page_version():
    assert KTCScraper.extract_players_version(ASYNC_PAGE) == "2611291630-397bf0d49a0647fa"
    assert (
        KTCScraper.player_pool_url("https://keeptradecut.com/dynasty-rankings", "2611291630-397bf0d49a0647fa")
        == "https://keeptradecut.com/dynasty-rankings/player-pool?v=2611291630-397bf0d49a0647fa&sr=2"
    )
    assert KTCScraper.player_pool_url("https://keeptradecut.com/fantasy-rankings", None) == (
        "https://keeptradecut.com/fantasy-rankings/player-pool"
    )


def test_empty_inline_array_falls_back_to_player_pool(monkeypatch):
    page_url = "https://keeptradecut.com/dynasty-rankings"
    calls = []

    def fake_fetch(url, headers=None):
        calls.append((url, headers))
        if url == page_url:
            return _Resp(text=ASYNC_PAGE)
        return _Resp(payload=[{"playerName": "Jahmyr Gibbs", "playerID": 1415, "position": "RB"}])

    monkeypatch.setattr(KTCScraper, "fetch_ktc_page", staticmethod(fake_fetch))
    monkeypatch.setattr(KTCScraper, "parse_player_data", staticmethod(lambda p: p))

    players = KTCScraper.scrape_players_from_array(page_url)

    assert [p["playerID"] for p in players] == [1415]
    assert calls[1] == (
        f"{page_url}/player-pool?v=2611291630-397bf0d49a0647fa&sr=2",
        {"Referer": page_url},
    )


def test_player_pool_non_json_returns_empty(monkeypatch):
    monkeypatch.setattr(KTCScraper, "fetch_ktc_page", staticmethod(lambda url, headers=None: _Resp(text="Forbidden")))
    assert KTCScraper.fetch_player_pool("https://keeptradecut.com/dynasty-rankings", ASYNC_PAGE) == []
