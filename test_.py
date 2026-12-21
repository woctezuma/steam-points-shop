import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests

import download_steam_card_exchange
import download_steam_points_shop
import find_missing_games
import find_removed_games
import utils

STEAMCARDEXCHANGE_RESPONSE = {
    "data": [
        [["220", "Half-Life 2"], ["1.23"]],
        [["440", "Team Fortress 2"], ["4.56"]],
        [["730", "Counter-Strike 2"], ["7.89"]],
    ],
}

STEAM_POINTS_SHOP_RESPONSE = {
    "response": {
        "apps": [
            {"appid": 440},
            {"appid": 730},
        ],
    },
}

STEAMSPY_DICO = {
    "220": {"name": "Half-Life 2"},
    "440": {"name": "Team Fortress 2"},
    "730": {"name": "Counter-Strike 2"},
}


def make_mock_response(payload, status_code=200):
    mock_response = Mock()
    mock_response.status_code = status_code
    mock_response.json.return_value = payload
    return mock_response


class TestDownloadSteamCardExchangeMethods(unittest.TestCase):
    def test_get_steamcardexchange_api_url(self):
        url = download_steam_card_exchange.get_steamcardexchange_api_url()
        assert url.startswith("https://www.steamcardexchange.net/")

    def test_get_steamcardexchange_api_params(self):
        params = download_steam_card_exchange.get_steamcardexchange_api_params()
        assert "GetBoosterPrices" in params

    def test_get_steamcardexchange_api_response(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_card_exchange.json")
            with patch(
                "download_steam_card_exchange.requests.get",
                return_value=make_mock_response(STEAMCARDEXCHANGE_RESPONSE),
            ) as mock_get:
                response = download_steam_card_exchange.get_steamcardexchange_api_response(
                    file_name,
                )
            assert mock_get.call_args.kwargs["timeout"] == 30
            assert response == STEAMCARDEXCHANGE_RESPONSE
            with open(file_name, encoding="utf-8") as f:
                assert json.load(f) == STEAMCARDEXCHANGE_RESPONSE

    def test_get_steamcardexchange_api_response_download_failure(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_card_exchange.json")
            with patch(
                "download_steam_card_exchange.requests.get",
                return_value=make_mock_response(None, status_code=500),
            ):
                with self.assertRaisesRegex(RuntimeError, "status code 500"):
                    download_steam_card_exchange.get_steamcardexchange_api_response(
                        file_name,
                    )
            assert not Path(file_name).exists()

    def test_get_steamcardexchange_api_response_timeout(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_card_exchange.json")
            with patch(
                "download_steam_card_exchange.requests.get",
                side_effect=requests.Timeout("timed out"),
            ):
                with self.assertRaisesRegex(RuntimeError, "Download failed"):
                    download_steam_card_exchange.get_steamcardexchange_api_response(
                        file_name,
                    )
            assert not Path(file_name).exists()

    def test_get_steamcardexchange_api_response_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_card_exchange.json")
            mock_response = make_mock_response(None)
            mock_response.json.side_effect = ValueError("invalid JSON")
            with patch(
                "download_steam_card_exchange.requests.get",
                return_value=mock_response,
            ):
                with self.assertRaisesRegex(RuntimeError, "invalid JSON"):
                    download_steam_card_exchange.get_steamcardexchange_api_response(
                        file_name,
                    )
            assert not Path(file_name).exists()

    def test_load_data_from_steam_card_exchange_force_download_failure(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_card_exchange.json")
            with open(file_name, "w", encoding="utf-8") as f:
                json.dump(STEAMCARDEXCHANGE_RESPONSE, f)
            with patch(
                "download_steam_card_exchange.requests.get",
                return_value=make_mock_response(None, status_code=500),
            ):
                with self.assertRaisesRegex(RuntimeError, "status code 500"):
                    download_steam_card_exchange.load_data_from_steam_card_exchange(
                        steamcardexchange_file_name=file_name,
                        force_download=True,
                    )

    def test_load_data_from_steam_card_exchange_allow_stale_cache(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_card_exchange.json")
            with open(file_name, "w", encoding="utf-8") as f:
                json.dump(STEAMCARDEXCHANGE_RESPONSE, f)
            with patch(
                "download_steam_card_exchange.requests.get",
                return_value=make_mock_response(None, status_code=500),
            ):
                dico = download_steam_card_exchange.load_data_from_steam_card_exchange(
                    steamcardexchange_file_name=file_name,
                    force_download=True,
                    allow_stale_cache=True,
                )
            assert len(dico) == 3

    def test_load_data_from_steam_card_exchange_stale_cache_required(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_card_exchange.json")
            with patch(
                "download_steam_card_exchange.requests.get",
                return_value=make_mock_response(None, status_code=500),
            ):
                with self.assertRaisesRegex(RuntimeError, "status code 500"):
                    download_steam_card_exchange.load_data_from_steam_card_exchange(
                        steamcardexchange_file_name=file_name,
                        force_download=True,
                        allow_stale_cache=True,
                    )

    def test_parse_steamcardexchange_api_response(self):
        dico = download_steam_card_exchange.parse_steamcardexchange_api_response(
            STEAMCARDEXCHANGE_RESPONSE,
            verbose=True,
        )
        assert len(dico) == 3
        assert dico["220"]["name"] == "Half-Life 2"

    def test_parse_steamcardexchange_api_response_empty(self):
        with self.assertRaises(ValueError):
            download_steam_card_exchange.parse_steamcardexchange_api_response(None)

    def test_load_data_from_steam_card_exchange(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_card_exchange.json")
            with patch(
                "download_steam_card_exchange.requests.get",
                return_value=make_mock_response(STEAMCARDEXCHANGE_RESPONSE),
            ):
                dico = download_steam_card_exchange.load_data_from_steam_card_exchange(
                    steamcardexchange_file_name=file_name,
                    force_download=True,
                    verbose=True,
                )
            assert len(dico) == 3

    def test_load_data_from_steam_card_exchange_from_cache(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_card_exchange.json")
            with open(file_name, "w", encoding="utf-8") as f:
                json.dump(STEAMCARDEXCHANGE_RESPONSE, f)
            with patch(
                "download_steam_card_exchange.requests.get",
                side_effect=AssertionError("Network should not be called"),
            ):
                dico = download_steam_card_exchange.load_data_from_steam_card_exchange(
                    steamcardexchange_file_name=file_name,
                    force_download=False,
                )
            assert len(dico) == 3


class TestDownloadSteamPointsShopMethods(unittest.TestCase):
    def test_get_steam_points_shop_api_url(self):
        url = download_steam_points_shop.get_steam_points_shop_api_url()
        assert url.startswith("https://api.steampowered.com/")

    def test_get_steam_points_shop_api_response(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_points_shop.json")
            with patch(
                "download_steam_points_shop.requests.get",
                return_value=make_mock_response(STEAM_POINTS_SHOP_RESPONSE),
            ) as mock_get:
                response = download_steam_points_shop.get_steam_points_shop_api_response(
                    file_name,
                )
            assert mock_get.call_args.kwargs["timeout"] == 30
            assert response == STEAM_POINTS_SHOP_RESPONSE
            with open(file_name, encoding="utf-8") as f:
                assert json.load(f) == STEAM_POINTS_SHOP_RESPONSE

    def test_get_steam_points_shop_api_response_download_failure(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_points_shop.json")
            with patch(
                "download_steam_points_shop.requests.get",
                return_value=make_mock_response(None, status_code=500),
            ):
                with self.assertRaisesRegex(RuntimeError, "status code 500"):
                    download_steam_points_shop.get_steam_points_shop_api_response(
                        file_name,
                    )
            assert not Path(file_name).exists()

    def test_get_steam_points_shop_api_response_timeout(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_points_shop.json")
            with patch(
                "download_steam_points_shop.requests.get",
                side_effect=requests.Timeout("timed out"),
            ):
                with self.assertRaisesRegex(RuntimeError, "Download failed"):
                    download_steam_points_shop.get_steam_points_shop_api_response(
                        file_name,
                    )
            assert not Path(file_name).exists()

    def test_get_steam_points_shop_api_response_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_points_shop.json")
            mock_response = make_mock_response(None)
            mock_response.json.side_effect = ValueError("invalid JSON")
            with patch(
                "download_steam_points_shop.requests.get",
                return_value=mock_response,
            ):
                with self.assertRaisesRegex(RuntimeError, "invalid JSON"):
                    download_steam_points_shop.get_steam_points_shop_api_response(
                        file_name,
                    )
            assert not Path(file_name).exists()

    def test_load_data_from_steam_points_shop_force_download_failure(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_points_shop.json")
            with open(file_name, "w", encoding="utf-8") as f:
                json.dump(STEAM_POINTS_SHOP_RESPONSE, f)
            with patch(
                "download_steam_points_shop.requests.get",
                return_value=make_mock_response(None, status_code=500),
            ):
                with self.assertRaisesRegex(RuntimeError, "status code 500"):
                    download_steam_points_shop.load_data_from_steam_points_shop(
                        steam_points_shop_file_name=file_name,
                        force_download=True,
                    )

    def test_load_data_from_steam_points_shop_allow_stale_cache(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_points_shop.json")
            with open(file_name, "w", encoding="utf-8") as f:
                json.dump(STEAM_POINTS_SHOP_RESPONSE, f)
            with patch(
                "download_steam_points_shop.requests.get",
                return_value=make_mock_response(None, status_code=500),
            ):
                dico = download_steam_points_shop.load_data_from_steam_points_shop(
                    steam_points_shop_file_name=file_name,
                    force_download=True,
                    allow_stale_cache=True,
                )
            assert len(dico) == 2

    def test_load_data_from_steam_points_shop_stale_cache_required(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_points_shop.json")
            with patch(
                "download_steam_points_shop.requests.get",
                return_value=make_mock_response(None, status_code=500),
            ):
                with self.assertRaisesRegex(RuntimeError, "status code 500"):
                    download_steam_points_shop.load_data_from_steam_points_shop(
                        steam_points_shop_file_name=file_name,
                        force_download=True,
                        allow_stale_cache=True,
                    )

    def test_parse_steam_points_shop_api_response(self):
        dico = download_steam_points_shop.parse_steam_points_shop_api_response(
            STEAM_POINTS_SHOP_RESPONSE,
            verbose=True,
        )
        assert len(dico) == 2
        assert dico["440"]["app_id"] == 440

    def test_parse_steam_points_shop_api_response_empty(self):
        with self.assertRaises(ValueError):
            download_steam_points_shop.parse_steam_points_shop_api_response(None)

    def test_load_data_from_steam_points_shop(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_points_shop.json")
            with patch(
                "download_steam_points_shop.requests.get",
                return_value=make_mock_response(STEAM_POINTS_SHOP_RESPONSE),
            ):
                dico = download_steam_points_shop.load_data_from_steam_points_shop(
                    steam_points_shop_file_name=file_name,
                    force_download=True,
                    verbose=True,
                )
            assert len(dico) == 2

    def test_load_data_from_steam_points_shop_from_cache(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_name = str(Path(tmp_dir) / "steam_points_shop.json")
            with open(file_name, "w", encoding="utf-8") as f:
                json.dump(STEAM_POINTS_SHOP_RESPONSE, f)
            with patch(
                "download_steam_points_shop.requests.get",
                side_effect=AssertionError("Network should not be called"),
            ):
                dico = download_steam_points_shop.load_data_from_steam_points_shop(
                    steam_points_shop_file_name=file_name,
                    force_download=False,
                )
            assert len(dico) == 2


class TestFindMissingGamesMethods(unittest.TestCase):
    def test_find_app_ids_missing_from_steam_card_exchange(self):
        card_exchange_dico = {
            "220": {"app_id": 220, "name": "Half-Life 2"},
            "440": {"app_id": 440, "name": "Team Fortress 2"},
        }
        points_shop_dico = {
            "440": {"app_id": 440},
            "730": {"app_id": 730},
        }
        with (
            patch(
                "find_missing_games.load_data_from_steam_card_exchange",
                return_value=card_exchange_dico,
            ) as mock_card_exchange,
            patch(
                "find_missing_games.load_data_from_steam_points_shop",
                return_value=points_shop_dico,
            ) as mock_points_shop,
            patch("find_missing_games.steamspypi.load", return_value=STEAMSPY_DICO),
        ):
            missing_app_ids = (
                find_missing_games.find_app_ids_missing_from_steam_card_exchange(
                    force_download=False,
                    verbose=True,
                    allow_stale_cache=True,
                )
            )
        assert missing_app_ids == ["730"]
        mock_card_exchange.assert_called_once_with(
            force_download=False,
            allow_stale_cache=True,
        )
        mock_points_shop.assert_called_once_with(
            force_download=False,
            allow_stale_cache=True,
        )


class TestFindRemovedGamesMethods(unittest.TestCase):
    def test_find_app_ids_removed_from_steam_points_shop(self):
        card_exchange_dico = {
            "220": {"app_id": 220, "name": "Half-Life 2"},
            "440": {"app_id": 440, "name": "Team Fortress 2"},
            "730": {"app_id": 730, "name": "Counter-Strike 2"},
        }
        points_shop_dico = {
            "440": {"app_id": 440},
            "730": {"app_id": 730},
        }
        with (
            patch(
                "find_removed_games.load_data_from_steam_card_exchange",
                return_value=card_exchange_dico,
            ) as mock_card_exchange,
            patch(
                "find_removed_games.load_data_from_steam_points_shop",
                return_value=points_shop_dico,
            ) as mock_points_shop,
        ):
            removed_app_ids = (
                find_removed_games.find_app_ids_removed_from_steam_points_shop(
                    force_download=False,
                    verbose=True,
                    allow_stale_cache=True,
                )
            )
        assert removed_app_ids == ["220"]
        mock_card_exchange.assert_called_once_with(
            force_download=False,
            allow_stale_cache=True,
        )
        mock_points_shop.assert_called_once_with(
            force_download=False,
            allow_stale_cache=True,
        )


class TestCommandLineInterfaces(unittest.TestCase):
    @patch("find_removed_games.find_app_ids_removed_from_steam_points_shop")
    def test_removed_games_cli_success(self, mock_find):
        mock_find.return_value = []

        assert find_removed_games.main([]) == 0
        mock_find.assert_called_once_with(
            force_download=True,
            verbose=True,
            allow_stale_cache=False,
        )

    @patch("find_removed_games.find_app_ids_removed_from_steam_points_shop")
    def test_removed_games_cli_download_failure(self, mock_find):
        mock_find.side_effect = RuntimeError("download failed")

        with patch("sys.stderr", new_callable=io.StringIO) as stderr:
            assert find_removed_games.main([]) == 1

        assert "download failed" in stderr.getvalue()

    @patch("find_missing_games.find_app_ids_missing_from_steam_card_exchange")
    def test_missing_games_cli_allow_stale_cache(self, mock_find):
        mock_find.return_value = []

        exit_code = find_missing_games.main(
            ["--no-force-download", "--no-verbose", "--allow-stale-cache"],
        )

        assert exit_code == 0
        mock_find.assert_called_once_with(
            force_download=False,
            verbose=False,
            allow_stale_cache=True,
        )

    @patch("find_missing_games.find_app_ids_missing_from_steam_card_exchange")
    def test_missing_games_cli_download_failure(self, mock_find):
        mock_find.side_effect = RuntimeError("download failed")

        with patch("sys.stderr", new_callable=io.StringIO) as stderr:
            assert find_missing_games.main([]) == 1

        assert "download failed" in stderr.getvalue()


class TestUtilsMethods(unittest.TestCase):
    def test_get_data_folder(self):
        data_folder = utils.get_data_folder()
        assert data_folder == "data/"

    def test_get_steamcardexchange_file_name(self):
        steam_card_exchange_file_name = utils.get_steamcardexchange_file_name()
        assert steam_card_exchange_file_name == "data/steam_card_exchange.json"

    def test_get_steam_points_shop_file_name(self):
        steam_points_shop_file_name = utils.get_steam_points_shop_file_name()
        assert steam_points_shop_file_name == "data/steam_points_shop.json"

    def test_get_steamcardexchange_url(self):
        app_id = None
        url = utils.get_steamcardexchange_url(app_id)
        assert url.startswith("https://www.steamcardexchange.net/")

    def test_get_steam_db_url(self):
        app_id = None
        url = utils.get_steam_db_url(app_id)
        assert url.startswith("https://steamdb.info/")

    def test_get_steam_points_shop_url(self):
        app_id = None
        url = utils.get_steam_points_shop_url(app_id)
        assert url.startswith("https://store.steampowered.com/points/shop/")

    def test_get_urls_for_markdown_display(self):
        app_id = None
        text = utils.get_urls_for_markdown_display(app_id)
        assert len(text) > 0


if __name__ == "__main__":
    unittest.main()
