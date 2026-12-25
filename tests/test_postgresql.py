import postgresql


class DummyCursor:
    def __init__(self, rows=None, description=None):
        self.rows = rows or []
        self.description = description or []
        self.executed = []
        self.rowcount = 1

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, query, params):
        self.executed.append((query, params))

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.rows[0] if self.rows else None


class DummyConnection:
    def __init__(self, cursor):
        self._cursor = cursor
        self.commit_called = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def cursor(self):
        return self._cursor

    def commit(self):
        self.commit_called += 1


def test_get_db_connection_wraps_psycopg2_errors(monkeypatch):
    def _raise_connect(**_kwargs):
        raise postgresql.psycopg2.Error("cannot connect")

    monkeypatch.setattr(postgresql.psycopg2, "connect", _raise_connect)

    try:
        postgresql.get_db_connection()
        assert False, "Expected DatabaseOperationError"
    except postgresql.DatabaseOperationError as exc:
        assert str(exc) == postgresql.SAFE_DB_ERROR_MESSAGE


def test_fetch_all_returns_rows_and_columns(monkeypatch):
    cursor = DummyCursor(
        rows=[("Widget", 3)],
        description=[("product_name",), ("quantity",)],
    )
    conn = DummyConnection(cursor)

    monkeypatch.setattr(postgresql, "get_db_connection", lambda: conn)

    rows, columns = postgresql.fetch_all(
        "SELECT product_name, quantity FROM inventory",
        include_columns=True,
    )

    assert rows == [("Widget", 3)]
    assert columns == ["product_name", "quantity"]
    assert cursor.executed == [
        ("SELECT product_name, quantity FROM inventory", ()),
    ]


def test_execute_non_query_executes_and_commits(monkeypatch):
    cursor = DummyCursor()
    conn = DummyConnection(cursor)

    monkeypatch.setattr(postgresql, "get_db_connection", lambda: conn)

    postgresql.execute_non_query("DELETE FROM inventory WHERE item_id = %s", (5,))

    assert cursor.executed == [
        ("DELETE FROM inventory WHERE item_id = %s", (5,)),
    ]
    assert conn.commit_called == 1


def test_is_database_available_false_when_connection_fails(monkeypatch):
    def _raise_db_error():
        raise postgresql.DatabaseOperationError(postgresql.SAFE_DB_ERROR_MESSAGE)

    monkeypatch.setattr(postgresql, "get_db_connection", _raise_db_error)

    assert postgresql.is_database_available() is False


def test_stock_and_sale_use_one_connection_with_bound_values(monkeypatch):
    cursor = DummyCursor(rows=[(17, 8, 3.25)])
    conn = DummyConnection(cursor)
    connections = iter([conn])
    monkeypatch.setattr(postgresql, "get_db_connection", lambda: next(connections))
    name = "Builder's square"
    postgresql.record_stock_change(name, 3, "Tools")
    assert [params for _, params in cursor.executed] == [(name,), (5, 17), (name, 3, "Tools")]
    assert all(name not in query for query, _ in cursor.executed)
