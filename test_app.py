import http.client
import json
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app import create_server, initialize_database, list_items, vote_for_item


class CoffeeRatingTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test.sqlite3"
        initialize_database(self.database_path)
        self.server = create_server(port=0, database_path=self.database_path)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.host, self.port = self.server.server_address

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp_dir.cleanup()

    def request(self, method, path):
        connection = http.client.HTTPConnection(self.host, self.port)
        connection.request(method, path)
        response = connection.getresponse()
        body = response.read()
        connection.close()
        return response.status, body

    def test_vote_is_saved_and_returned_by_api(self):
        status, body = self.request("POST", "/items/1/vote")
        result = json.loads(body)

        self.assertEqual(status, 200)
        self.assertEqual(result["item"]["votes"], 1)
        self.assertEqual(result["items"][0]["id"], 1)
        initialize_database(self.database_path)
        self.assertEqual(list_items(self.database_path)[0]["votes"], 1)

    def test_concurrent_votes_are_all_counted(self):
        with ThreadPoolExecutor(max_workers=10) as pool:
            responses = list(
                pool.map(
                    lambda _: self.request("POST", "/items/1/vote"),
                    range(25),
                )
            )

        self.assertTrue(all(status == 200 for status, _ in responses))
        self.assertEqual(list_items(self.database_path)[0]["votes"], 25)

    def test_unknown_item_returns_404(self):
        status, body = self.request("POST", "/items/999/vote")

        self.assertEqual(status, 404)
        self.assertEqual(json.loads(body), {"error": "Coffee not found"})

    def test_items_are_sorted_by_votes(self):
        vote_for_item(2, self.database_path)
        vote_for_item(2, self.database_path)

        self.assertEqual(list_items(self.database_path)[0]["id"], 2)


if __name__ == "__main__":
    unittest.main()
