import os
from urllib.parse import urlparse

class DownloadValidator:
    SUPPORTED_MODES = ('mp3', 'mp4')
    ERROR_MESSAGES = {
        'url_missing': "Error: URL missing",
        'url_invalid': "Error: Enter a valid http(s) link",
        'path_missing': "Error: Choose a destination folder",
        'unsupported_mode': "Error: Unsupported mode. Supported: {}"
    }

    @staticmethod
    def validate(url, mode, path):
        if not url:
            return DownloadValidator.ERROR_MESSAGES['url_missing']
        if not DownloadValidator._is_url(url):
            return DownloadValidator.ERROR_MESSAGES['url_invalid']
        if not path or not path.strip():
            return DownloadValidator.ERROR_MESSAGES['path_missing']
        if mode not in DownloadValidator.SUPPORTED_MODES:
            modes_str = ", ".join(DownloadValidator.SUPPORTED_MODES)
            return DownloadValidator.ERROR_MESSAGES['unsupported_mode'].format(modes_str)
        return None

    @staticmethod
    def _is_url(url):
        try:
            parsed = urlparse(url.strip())
        except (AttributeError, ValueError):
            return False
        
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    
class FolderValidator:
    @staticmethod
    def validate(folder_path):
        return not FolderValidator._contains_subfolders(folder_path)
    
    @staticmethod
    def _contains_subfolders(folder_path):
        return any(os.path.isdir(os.path.join(folder_path, f)) for f in os.listdir(folder_path))

class WatcherValidator:
    MIN_POLL_INTERVAL = 60
    DEFAULT_POLL_INTERVAL = 1440

    ERROR_MESSAGES = {
        'url_missing': "Section URL must be an https YouTube link",
        'empty_display_name': "Provide a section/display name",
        'parent_folder_missing': "Destination's parent folder must exist",
        'wrong_type_or_value': f"Poll interval must be a whole number, at least {MIN_POLL_INTERVAL}",
        'bad_mode': "Mode must be mp3 or mp4",
        'bad_quality': "Pick a quality",
    }
    
    @staticmethod
    def validate(section_info: dict):
        if not WatcherValidator._is_url(section_info["section_url"]):
            return WatcherValidator.ERROR_MESSAGES['url_missing']
        if not WatcherValidator._has_section_name(section_info["section_name"]):
            return WatcherValidator.ERROR_MESSAGES['empty_display_name']
        if not WatcherValidator._has_destination_path(section_info["destination_path"]):
            return WatcherValidator.ERROR_MESSAGES['parent_folder_missing']
        if not WatcherValidator._is_poll_interval_int(section_info["poll_interval"]):
            return WatcherValidator.ERROR_MESSAGES['wrong_type_or_value']
        if section_info["mode"] not in DownloadValidator.SUPPORTED_MODES:
            return WatcherValidator.ERROR_MESSAGES['bad_mode']
        if not WatcherValidator._is_non_blank(section_info["quality"]):
            return WatcherValidator.ERROR_MESSAGES['bad_quality']

        return None

    @staticmethod
    def validate_form(display_name, destination, poll_interval):
        if not WatcherValidator._has_section_name(display_name):
            return WatcherValidator.ERROR_MESSAGES['empty_display_name']
        if not WatcherValidator._has_destination_path(destination):
            return WatcherValidator.ERROR_MESSAGES['parent_folder_missing']
        if poll_interval is not None and not WatcherValidator._is_poll_interval_int(poll_interval):
            return WatcherValidator.ERROR_MESSAGES['wrong_type_or_value']
        return None

    @staticmethod
    def _is_url(url):
        try:
            parsed = urlparse(url.strip())
        except (AttributeError, ValueError):
            return False
        
        return parsed.scheme == "https" and parsed.hostname in ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com")

    @staticmethod
    def _has_section_name(name) -> bool:
        return WatcherValidator._is_non_blank(name)

    @staticmethod
    def _has_destination_path(path) -> bool:
        if not WatcherValidator._is_non_blank(path):
            return False
        parent = os.path.dirname(path.strip().rstrip("/\\"))
        return os.path.isdir(parent)

    @staticmethod
    def _is_poll_interval_int(poll_interval) -> bool:          
        try:
            return int(poll_interval) >= WatcherValidator.MIN_POLL_INTERVAL
        except (ValueError, TypeError):
            return False

    @staticmethod
    def _is_non_blank(text) -> bool:
        return bool(text and text.strip())
