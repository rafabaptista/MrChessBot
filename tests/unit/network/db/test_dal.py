import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from pymongo.errors import PyMongoError

import tests.support  # noqa: F401
from model.arena import Arena
from model.swiss import Swiss
from network.db import dal


class TestDal(unittest.TestCase):
    def _mock_mongo_client(self, mock_client_cls, collection_name):
        client = MagicMock()
        database = MagicMock()
        collection = MagicMock()
        mock_client_cls.return_value = client
        client.__getitem__.return_value = database
        database.__getitem__.return_value = collection
        return client, database, collection

    @patch("network.db.dal.MongoClient")
    def test_check_db_connection_success(self, mock_client_cls):
        client, database, collection = self._mock_mongo_client(mock_client_cls, "keep_alive")
        client.__enter__.return_value = client

        result = dal.check_db_connection()

        self.assertTrue(result)
        mock_client_cls.assert_called_once_with(dal.db_client)
        client.__enter__.assert_called_once()
        client.__exit__.assert_called_once()
        client.__getitem__.assert_called_once_with(dal.db_name)
        database.__getitem__.assert_called_once_with("keep_alive")
        collection.find.assert_called_once_with({"is_alive": "1"})

    @patch("network.db.dal.MongoClient")
    def test_check_db_connection_handles_pymongo_error(self, mock_client_cls):
        mock_client_cls.side_effect = PyMongoError("connection failed")

        self.assertFalse(dal.check_db_connection())

    @patch("network.db.dal.insert_tournament_db_data", return_value=True)
    def test_insert_new_swiss_tournament(self, mock_insert):
        swiss = Swiss(
            title="Swiss Night",
            description="Weekly",
            clock=10,
            increment=5,
            hour=1,
            minute=30,
            rounds=5,
            interval=30,
        )

        result = dal.insert_new_swiss_tournament(swiss, "p1")

        self.assertTrue(result)
        mock_insert.assert_called_once_with(
            {
                "type": "S",
                "pattern_name": "p1",
                "title": "Swiss Night",
                "description": "Weekly",
                "clock": 10,
                "increment": 5,
                "hour": 25,
                "minute": 30,
                "rounds": 5,
                "interval": 30,
            }
        )

    @patch("network.db.dal.insert_tournament_db_data", return_value=True)
    def test_insert_new_arena_tournament(self, mock_insert):
        arena = Arena(
            title="Arena Night",
            description="Blitz",
            clock=3,
            increment=2,
            hour=0,
            minute=15,
            duration=60,
        )

        result = dal.insert_new_arena_tournament(arena, "p2")

        self.assertTrue(result)
        mock_insert.assert_called_once_with(
            {
                "type": "A",
                "pattern_name": "p2",
                "title": "Arena Night",
                "description": "Blitz",
                "clock": 3,
                "increment": 2,
                "hour": 24,
                "minute": 15,
                "duration": 60,
            }
        )

    @patch("network.db.dal.MongoClient")
    def test_insert_tournament_db_data_success(self, mock_client_cls):
        client, database, collection = self._mock_mongo_client(mock_client_cls, "torneios")
        collection.insert_one.return_value = SimpleNamespace(inserted_id="oid123")
        payload = {"title": "Blitz"}

        result = dal.insert_tournament_db_data(payload)

        self.assertTrue(result)
        database.__getitem__.assert_called_once_with("torneios")
        collection.insert_one.assert_called_once_with(payload)
        client.close.assert_called_once()

    @patch("network.db.dal.MongoClient")
    def test_insert_tournament_db_data_returns_false_when_no_id(self, mock_client_cls):
        client, _database, collection = self._mock_mongo_client(mock_client_cls, "torneios")
        collection.insert_one.return_value = SimpleNamespace(inserted_id=None)

        result = dal.insert_tournament_db_data({"title": "Blitz"})

        self.assertFalse(result)
        client.close.assert_called_once()

    @patch("network.db.dal.MongoClient")
    def test_load_tournament_list(self, mock_client_cls):
        client, database, collection = self._mock_mongo_client(mock_client_cls, "torneios")
        docs = [{"title": "T1", "hour": 19}, {"title": "T2", "hour": 21}]
        cursor = MagicMock()
        cursor.sort.return_value = docs
        collection.find.return_value = cursor

        result = dal.load_tournament_list("p1")

        self.assertEqual(result, tuple(docs))
        database.__getitem__.assert_called_once_with("torneios")
        collection.find.assert_called_once_with({"pattern_name": "p1"})
        cursor.sort.assert_called_once_with("hour")
        client.close.assert_called_once()

    @patch("network.db.dal.MongoClient")
    def test_delete_tournament_success_and_not_found(self, mock_client_cls):
        client, _database, collection = self._mock_mongo_client(mock_client_cls, "torneios")
        collection.delete_one.return_value = SimpleNamespace(deleted_count=1)

        self.assertTrue(dal.delete_tournament("p1", "Blitz"))
        collection.delete_one.assert_called_once_with(
            {
                "pattern_name": {"$eq": "p1"},
                "title": {"$eq": "Blitz"},
            }
        )
        client.close.assert_called_once()

        collection.delete_one.return_value = SimpleNamespace(deleted_count=0)
        self.assertFalse(dal.delete_tournament("p1", "Missing"))

    @patch("network.db.dal.MongoClient")
    def test_delete_all_tournaments_by_pattern_name_success_and_not_found(self, mock_client_cls):
        client, _database, collection = self._mock_mongo_client(mock_client_cls, "torneios")
        collection.delete_many.return_value = SimpleNamespace(deleted_count=3)

        self.assertTrue(dal.delete_all_tournaments_by_pattern_name("p1"))
        collection.delete_many.assert_called_once_with({"pattern_name": {"$eq": "p1"}})
        client.close.assert_called_once()

        collection.delete_many.return_value = SimpleNamespace(deleted_count=0)
        self.assertFalse(dal.delete_all_tournaments_by_pattern_name("empty"))

    def test_fix_hour_for_database(self):
        self.assertEqual(dal.fix_hour_for_database(0), 24)
        self.assertEqual(dal.fix_hour_for_database(1), 25)
        self.assertEqual(dal.fix_hour_for_database(2), 26)
        for hour in (3, 12, 23):
            with self.subTest(hour=hour):
                self.assertEqual(dal.fix_hour_for_database(hour), hour)


if __name__ == "__main__":
    unittest.main()
