import pytest
from unittest.mock import Mock, ANY

from view.settings_view import SettingsView

from helpers import find_menu, choose, find_entry, find_label, find_button, is_shown

@pytest.fixture
def setting_view(tk_root, fake_setting_controller, immediate_dispatcher):
    view = SettingsView(tk_root)
    view.set_thread_dispatcher(immediate_dispatcher)
    view.set_controllers(fake_setting_controller)
    
    yield view
    view.destroy()

def test_opening_shows_the_saved_queue_settings(setting_view):
    downloads = find_menu(setting_view, ['1', '2', '3', '4'])
    transcode = find_menu(setting_view, ['1', '2'])
    queue = find_menu(setting_view, ['50', '100', '200'])

    encoder = find_menu(setting_view, ['CPU (default)', 'NVIDIA NVENC', 'Intel QSV'])

    mode = find_menu(setting_view, ['MP3', 'MP4'])
    quality = find_menu(setting_view, ["360p", "480p", "720p", "1080p", "2K", "4K"])

    poll_entry = find_entry(setting_view)

    assert downloads.get() == '3'
    assert transcode.get() == '2'
    assert encoder.get() == 'Intel QSV'
    assert mode.get() == 'MP4'
    assert quality.get() =='1080p'
    assert queue.get() == '100'
    assert poll_entry.get() == '60'

def test_if_encoders_are_checked_when_opened(setting_view, fake_setting_controller):
    fake_setting_controller.detect_encoders.assert_called_once_with(on_done = ANY)

def test_choosing_an_encoder_saves_it(setting_view, fake_setting_controller):
    encoder_menu = find_menu(setting_view, ['CPU (default)', 'NVIDIA NVENC', 'Intel QSV'])

    choose(encoder_menu, "NVIDIA NVENC")
    fake_setting_controller.set_general_encoder.assert_called_once_with("NVENC")

def test_on_parallel_downloads_changed(setting_view, fake_setting_controller):
    download_menu = find_menu(setting_view, ['1', '2', '3', '4'])

    choose(download_menu, '1')
    fake_setting_controller.set_parallel_downloads.assert_called_once_with('1')

def test_on_parallel_transcodes_changed(setting_view, fake_setting_controller):
    transcode_menu = find_menu(setting_view, ['1', '2'])

    choose(transcode_menu, '1')
    fake_setting_controller.set_parallel_transcodes.assert_called_once_with('1')

def test_on_queue_limit_changed(setting_view, fake_setting_controller):
    queue_menu = find_menu(setting_view, ['50', '100', '200'])

    choose(queue_menu, '200')
    fake_setting_controller.set_queue_limit.assert_called_once_with('200')

def test_on_watch_mode_changed(setting_view, fake_setting_controller):
    mode_menu = find_menu(setting_view, ['MP3', 'MP4'])

    choose(mode_menu, 'MP3')
    fake_setting_controller.set_watch_mode.assert_called_once_with('MP3'.lower())

def test_on_quality_changed(setting_view, fake_setting_controller):
    quality_menu = find_menu(setting_view, ["360p", "480p", "720p", "1080p", "2K", "4K"])

    choose(quality_menu, '720p')
    fake_setting_controller.set_watch_quality.assert_called_once_with('720p')

def test_on_watch_mode_changed_the_quality_changes(setting_view, fake_setting_controller):
    mode_menu = find_menu(setting_view, ['MP3', 'MP4'])

    fake_setting_controller.get_watch_mode.return_value = "mp3"
    fake_setting_controller.get_watch_quality.return_value = "128 kbps"

    choose(mode_menu, 'MP3')
    fake_setting_controller.set_watch_mode.assert_called_once_with('MP3'.lower())

    quality = find_menu(setting_view, ["128 kbps", "192 kbps", "256 kbps", "320 kbps"])

    assert quality.get() == '128 kbps'

def test_typing_a_poll_interval_saves_it(setting_view, fake_setting_controller):
    poll_entry = find_entry(setting_view)

    poll_entry.delete(0, "end")
    poll_entry.insert(0, '80')

    commit_interval(setting_view)

    fake_setting_controller.set_watch_poll_interval.assert_called_once_with('80')

def test_typing_a_poll_interval_below_minimum_fails(setting_view, fake_setting_controller):
    poll_entry = find_entry(setting_view)

    poll_entry.delete(0, "end")
    poll_entry.insert(0, '20')

    fake_setting_controller.set_watch_poll_interval.return_value = False
    commit_interval(setting_view)

    assert find_label(setting_view, "Enter an interval number, 60 or more")
    assert poll_entry.get() == "60"

def test_encoder_redetect_button_is_disabled_whilst_it_is_detecting(setting_view, fake_setting_controller):
    fake_setting_controller.detect_encoders.reset_mock() # count starts at 0 again, Because my _refresh_settings calls once at the start

    redetect = find_button(setting_view, "Re-detect encoders")
    redetect.invoke()

    fake_setting_controller.detect_encoders.assert_called_once_with(on_done = ANY, force_refresh=True)

    redetect.invoke()
    assert fake_setting_controller.detect_encoders.call_count == 1

def test_encoder_redetect_button_is_active_after_detection_is_finished(setting_view, fake_setting_controller):
    fake_setting_controller.detect_encoders.reset_mock() # count starts at 0 again, Because my _refresh_settings calls once at the start

    redetect = find_button(setting_view, "Re-detect encoders")
    redetect.invoke()

    fake_setting_controller.detect_encoders.assert_called_once_with(on_done = ANY, force_refresh=True) # 1
    on_done = fake_setting_controller.detect_encoders.call_args.kwargs['on_done']
    on_done()

    redetect.invoke()
    fake_setting_controller.detect_encoders.assert_called_with(on_done = ANY, force_refresh=True) # 2
    assert fake_setting_controller.detect_encoders.call_count == 2

def test_update_button_is_disabled_while_it_is_updating(setting_view, fake_setting_controller):
    update = find_button(setting_view, "Update")
    update.invoke()

    fake_setting_controller.check_for_updates.assert_called_once_with(on_status=ANY, on_done=ANY)

    update.invoke()
    assert find_label(setting_view, "Checking and Updating")
    assert fake_setting_controller.check_for_updates.call_count == 1

def test_update_button_is_active_after_update_is_finished(setting_view, fake_setting_controller):
    update = find_button(setting_view, "Update")
    update.invoke()

    fake_setting_controller.check_for_updates.assert_called_once_with(on_status=ANY, on_done=ANY) # 1
    on_done = fake_setting_controller.check_for_updates.call_args.kwargs['on_done']
    on_done()

    update.invoke()
    assert fake_setting_controller.check_for_updates.call_count == 2

def test_shows_home_page_when_clicked_and_not_other_pages(setting_view):
    general = find_label(setting_view, "General Settings")
    home_page = find_label(setting_view, "Home Settings")
    explore_page = find_label(setting_view, "Explore View & Watcher Settings")

    assert is_shown(general, setting_view) # Default should be in general view
    assert not is_shown(home_page, setting_view)
    assert not is_shown(explore_page, setting_view)

    find_button(setting_view, "Home View").invoke()

    assert is_shown(home_page, setting_view)
    assert not is_shown(general, setting_view)
    assert not is_shown(explore_page, setting_view)

def test_shows_explore_page_when_clicked_and_not_other_pages(setting_view):
    general = find_label(setting_view, "General Settings")
    home_page = find_label(setting_view, "Home Settings")
    explore_page = find_label(setting_view, "Explore View & Watcher Settings")

    assert is_shown(general, setting_view)
    assert not is_shown(home_page, setting_view)
    assert not is_shown(explore_page, setting_view)

    find_button(setting_view, "Explore View").invoke()

    assert is_shown(explore_page, setting_view)
    assert not is_shown(general, setting_view)
    assert not is_shown(home_page, setting_view)

def test_restart_button_asks_the_app_to_restart(setting_view):
    restart_callback = Mock()
    setting_view.set_restart_callback(restart_callback)

    find_button(setting_view, "Restart now").invoke()

    restart_callback.assert_called_once()

# Helper
def commit_interval(view):
    view._on_watch_interval_committed()