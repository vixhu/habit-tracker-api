from d1_bridge import Connection, _tx_keyword


def test_connection_batch_url():
    conn = Connection("https://example.com/bridge", "secret")
    assert conn._sql_url == "https://example.com/bridge/sql"
    assert conn._batch_url == "https://example.com/bridge/batch"


def test_tx_keywords():
    assert _tx_keyword("BEGIN") == "BEGIN"
    assert _tx_keyword("  commit  ") == "COMMIT"
