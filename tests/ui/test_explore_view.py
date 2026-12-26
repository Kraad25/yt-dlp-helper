import pytest
from unittest.mock import ANY

from view.explorer_view import ExplorerView
from view.custom_dialogbox import BackFillDialog

from helpers import find_button, find_entry, find_label, is_shown, find_checkboxes

@pytest.fixture
def explore_view(tk_root, fake_explore_controller, fake_folder_controller, fake_setting_controller, immediate_dispatcher):
    view = ExplorerView(tk_root)
    view.set_thread_dispatcher(immediate_dispatcher)
    view.set_controllers(fake_explore_controller, fake_folder_controller, fake_setting_controller)

    yield view
    view.destroy()    

# Searching Tests
def test_empty_search_query_does_not_call_search(explore_view, fake_explore_controller):
    search(explore_view, "")

    find_button(explore_view, "🔍").invoke()
    
    fake_explore_controller.search.assert_not_called()

def test_search_query_calls_search(explore_view, fake_explore_controller):
    search(explore_view, text="Hail To The King")

    find_button(explore_view, "🔍").invoke()
    
    fake_explore_controller.search.assert_called_once_with("Hail To The King", on_results=ANY, on_error=ANY)

def test_show_more_is_shown_after_a_search(explore_view, fake_explore_controller):
    show_more = find_button(explore_view, "Show more")

    assert not is_shown(show_more, explore_view)

    search(explore_view)

    find_button(explore_view, "🔍").invoke()
    batch = get_batch(batch_1=True)
    has_more=True

    results_ready = fake_explore_controller.search.call_args.kwargs['on_results']
    results_ready(batch, has_more)

    assert is_shown(show_more, explore_view)

def test_clicking_show_more_results_in_extra_results(explore_view, fake_explore_controller):
    search(explore_view)

    batch = get_batch(batch_1=True)
    has_more = True

    find_button(explore_view, "🔍").invoke()

    results_ready = fake_explore_controller.search.call_args.kwargs['on_results']
    results_ready(batch, has_more)

    find_button(explore_view, "Show more").invoke()
    fake_explore_controller.show_more_search.assert_called_once_with(on_results = ANY, on_error = ANY)

def test_clicking_show_more_and_if_it_has_no_more_the_show_more_button_disappears(explore_view, fake_explore_controller):
    search(explore_view)

    
    batch_1 = get_batch(batch_1=True)
    has_more_1 = True

    find_button(explore_view, "🔍").invoke()

    results_ready = fake_explore_controller.search.call_args.kwargs['on_results']
    results_ready(batch_1, has_more_1)

    batch_2 = get_batch(batch_2=True)
    has_more_2 = False
    
    show_more = find_button(explore_view, "Show more")
    show_more.invoke()

    results_ready = fake_explore_controller.show_more_search.call_args.kwargs["on_results"]
    results_ready(batch_2, has_more_2)

    assert not is_shown(show_more, explore_view)

def test_on_search_error_is_shown_to_the_user(explore_view, fake_explore_controller):
    search(explore_view)

    find_button(explore_view, "🔍").invoke()
    
    error_callback = fake_explore_controller.search.call_args.kwargs["on_error"]
    error_callback("Network Issue")

    assert find_label(explore_view, "Network Issue")

# Browsing Tests
def test_clicking_channel_calls_browse_channel(explore_view, fake_explore_controller):
    search(explore_view)

    find_button(explore_view, "🔍").invoke()

    batch = get_batch(batch_1=True)
    has_more = False

    results_ready = fake_explore_controller.search.call_args.kwargs['on_results']
    results_ready(batch, has_more)

    channel_name = "Avenged Sevenfold"
    channel_url = "https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g"

    click_channel(explore_view, channel_url, channel_name)

    fake_explore_controller.browse_channel.assert_called_once_with(channel_url, on_ready=ANY, on_error=ANY)

def test_clicking_channel_lets_you_browse_channel_sections(explore_view, fake_explore_controller):
    search_to_section(explore_view, fake_explore_controller)

    video_section = find_button(explore_view, "Videos")
    short_section = find_button(explore_view, "Shorts")
    live_section = find_button(explore_view, "Live")
    release_section = find_button(explore_view, "Releases")
    playlist_section = find_button(explore_view, "Playlists")

    assert is_shown(video_section, explore_view)
    assert is_shown(short_section, explore_view)
    assert is_shown(live_section, explore_view)
    assert is_shown(release_section, explore_view)
    assert is_shown(playlist_section, explore_view)

def test_section_tabs_renders_their_results(explore_view, fake_explore_controller):
    search_to_section(explore_view, fake_explore_controller)

    video_section = find_button(explore_view, "Videos")
    video_section.invoke()

    video_section_url = "https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g/videos"

    fake_explore_controller.browse_section.assert_called_once_with(video_section_url, on_ready=ANY, on_error=ANY)
    on_section_ready = fake_explore_controller.browse_section.call_args.kwargs["on_ready"]

    batch = get_batch(batch_2=True)
    has_more = False

    on_section_ready(batch, has_more)

    for video in batch:
        text_part = video["title"]
        video_exists = find_label(explore_view, text_part)
        assert video_exists

def test_show_more_section_is_shown_is_enabled_after_results_are_shown(explore_view, fake_explore_controller):
    search_to_section(explore_view, fake_explore_controller)

    show_more = find_button(explore_view, "Show more")
    assert not is_shown(show_more, explore_view)

    video_section = find_button(explore_view, "Videos")
    video_section.invoke()
    video_section_url = "https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g/videos"
    
    on_section_ready = fake_explore_controller.browse_section.call_args.kwargs["on_ready"]

    batch = get_batch(batch_2=True)
    has_more = True

    on_section_ready(batch, has_more)

    assert is_shown(show_more, explore_view)

def test_show_more_is_not_show_if_it_does_not_have_more(explore_view, fake_explore_controller):
    search_to_section(explore_view, fake_explore_controller)

    show_more = find_button(explore_view, "Show more")
    assert not is_shown(show_more, explore_view)

    video_section = find_button(explore_view, "Videos")
    video_section.invoke()    
    
    on_section_ready = fake_explore_controller.browse_section.call_args.kwargs["on_ready"]

    batch = get_batch(batch_2=True)
    has_more = False

    on_section_ready(batch, has_more)

    assert not is_shown(show_more, explore_view)

def test_clicking_show_more_shows_extra_results(explore_view, fake_explore_controller):
    search_to_section(explore_view, fake_explore_controller)

    video_section = find_button(explore_view, "Videos")
    video_section.invoke()
    
    on_section_ready = fake_explore_controller.browse_section.call_args.kwargs["on_ready"]

    batch_1 = get_batch(batch_1=True)
    has_more_1 = True

    on_section_ready(batch_1, has_more_1)

    find_button(explore_view, "Show more").invoke()
    fake_explore_controller.show_more_section.assert_called_once_with(on_ready=ANY, on_error=ANY)

    batch_2 = get_batch(batch_2=True)
    has_more_2 = False

    on_section_ready(batch_2, has_more_2)

    all_videos = batch_1 + batch_2

    for video in all_videos:
        text = video["title"]
        video_exists = find_label(explore_view, text)
        assert video_exists

def test_on_browse_error_shows_user_the_error(explore_view, fake_explore_controller):
    search_to_section(explore_view, fake_explore_controller)

    video_section = find_button(explore_view, "Videos")
    video_section.invoke()
    
    on_section_ready = fake_explore_controller.browse_section.call_args.kwargs["on_ready"]

    batch_1 = get_batch(batch_1=True)
    has_more_1 = True

    on_section_ready(batch_1, has_more_1)

    find_button(explore_view, "Show more").invoke()
    fake_explore_controller.show_more_section.assert_called_once_with(on_ready=ANY, on_error=ANY)

    on_error = fake_explore_controller.show_more_section.call_args.kwargs["on_error"]
    on_error("Network Error")

    assert find_label(explore_view, "Network Error")

def test_search_to_section_and_search_again_and_the_sections_and_back_buttons_are_hidden(explore_view, fake_explore_controller):
    search_to_section(explore_view, fake_explore_controller)

    video_section = find_button(explore_view, "Videos")
    short_section = find_button(explore_view, "Shorts")
    live_section = find_button(explore_view, "Live")
    release_section = find_button(explore_view, "Releases")
    playlist_section = find_button(explore_view, "Playlists")
    back_button = find_button(explore_view, "Back")

    search(explore_view, text="Avenged Sevenfold")
    find_button(explore_view, "🔍").invoke()

    assert not is_shown(video_section, explore_view)
    assert not is_shown(short_section, explore_view)
    assert not is_shown(live_section, explore_view)
    assert not is_shown(release_section, explore_view)
    assert not is_shown(playlist_section, explore_view)
    assert not is_shown(back_button, explore_view)

def test_pressing_back_shows_the_previous_results(explore_view, fake_explore_controller):
    search_to_section(explore_view, fake_explore_controller)  

    video_section = find_button(explore_view, "Videos")
    video_section.invoke()  
    
    on_section_ready = fake_explore_controller.browse_section.call_args.kwargs["on_ready"]

    batch_1 = get_batch(batch_1=True)
    batch_2 = get_batch(batch_2=True)
    has_more_2 = True

    on_section_ready(batch_2, has_more_2)

    find_button(explore_view, "Back").invoke()

    for video in batch_1:
        text_part = video["title"]
        video_exists = find_label(explore_view, text_part)
        assert video_exists

    with pytest.raises(AssertionError):
        find_label(explore_view, "Meruem AMV - Hail to the King")

# Download Test
def test_empty_destination_does_not_call_download(explore_view, fake_explore_controller):
    fill_form(explore_view, "")
    batch = get_batch(batch_1=True)

    item = batch[0]
    right_click_download(explore_view, item_data=item)
    
    fake_explore_controller.download.assert_not_called()


def test_download_request_is_sent_when_download_is_clicked(explore_view, fake_explore_controller):
    fill_form(explore_view)
    batch = get_batch(batch_1=True)    

    item = batch[0]
    right_click_download(explore_view, item_data=item)

    url='https://www.youtube.com/watch?v=DelhLppPSxY'

    fake_explore_controller.download.assert_called_once_with(url, 'mp3', '192 kbps', 'C:/music', ANY)

def test_refused_download_does_not_save_the_folder(explore_view, fake_explore_controller, fake_folder_controller):
    fake_explore_controller.download.return_value = False # Delibertaly send None/False back when download is pressed to signify failure

    fill_form(explore_view)
    batch = get_batch(batch_1=True)    

    item = batch[0]
    right_click_download(explore_view, item_data=item)

    fake_folder_controller.store_destination_path.assert_not_called()

def test_accepted_download_saves_the_folder(explore_view, fake_explore_controller, fake_folder_controller):
    fill_form(explore_view)

    batch = get_batch(batch_1=True)

    item = batch[0]
    right_click_download(explore_view, item_data=item)

    fake_folder_controller.store_destination_path.assert_called_once_with("C:/music")

def test_choosing_mp4_sends_mp4_as_mode_and_the_quality_respectively_when_download_is_clicked(explore_view, fake_explore_controller):
    fill_form(explore_view)
    find_button(explore_view, "Mp4").invoke()

    batch = get_batch(batch_1=True)
    item = batch[0]
    right_click_download(explore_view, item_data=item)

    url='https://www.youtube.com/watch?v=DelhLppPSxY'

    fake_explore_controller.download.assert_called_once_with(url, 'mp4', '360p', 'C:/music', ANY)

def test_download_queue_is_shown_to_the_user(explore_view, fake_explore_controller):
    queue_callback = fake_explore_controller.set_on_queue_update_callback.call_args.args[0]

    fake_explore_controller.get_queue_status.return_value = {
        "downloading": 2,
        "waiting": 0,
        "transcoding": 0,
        "finished": 1,
        "failed": 1,
    }
    queue_callback()

    text = 'Downloading: 2   Waiting: 0   Transcoding: 0   Finished: 1   Failed: 1'
    assert find_label(explore_view, text)

def test_queue_summary_is_shown_to_the_user(explore_view, fake_explore_controller):
    queue_callback = fake_explore_controller.set_on_queue_update_callback.call_args.args[0]

    fake_explore_controller.get_queue_status.return_value = {"downloading": 0, "waiting": 0, "transcoding": 0, "finished": 2, "failed": 1}

    queue_callback()

    assert find_label(explore_view, "Downloaded: 2 items, Failed: 1")

# Dialog Test
def test_watchlist_dialog_triggers_when_a_section_is_added_to_watchlist(explore_view, fake_explore_controller):
    fill_form(explore_view)
    search_to_section(explore_view, fake_explore_controller)

    video_section = find_button(explore_view, "Videos")
    video_section.invoke()
    
    on_section_ready = fake_explore_controller.browse_section.call_args.kwargs["on_ready"]

    batch_1 = get_batch(batch_1=True)
    has_more_1 = True

    on_section_ready(batch_1, has_more_1)

    add_section_to_watchlist(explore_view)

    channel_name = "Avenged Sevenfold"
    section_title = "Videos"
    text = f"Watching: {channel_name} — {section_title}"

    assert find_label(explore_view, text)
    
def test_watchlist_dialog_returns_the_watchrules(explore_view, fake_explore_controller, tmp_path):
    fill_form(explore_view, tmp_path) # Needs real folder since validator checks that
    search_to_section(explore_view, fake_explore_controller)

    video_section = find_button(explore_view, "Videos")
    video_section.invoke()
    video_section_url = "https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g/videos"
    
    on_section_ready = fake_explore_controller.browse_section.call_args.kwargs["on_ready"]

    batch_1 = get_batch(batch_1=True)
    has_more_1 = True

    on_section_ready(batch_1, has_more_1)

    add_section_to_watchlist(explore_view)
    find_button(explore_view, "Next →").invoke()

    channel_name = "Avenged Sevenfold"
    section_title = "Videos"
    display_name = f"{channel_name} - {section_title}"
    destination_path = f"{tmp_path}\\{channel_name}"
    mode = None
    quality = None
    auto_download = False
    poll_interval = None

    fake_explore_controller.start_watch.assert_called_once_with(display_name, destination_path, auto_download, poll_interval, mode, quality, ANY, ANY)

def test_backfill_dialog_is_triggered(explore_view):
    items = get_item()
    truncated = False

    open_backfill(explore_view, items, truncated)

    assert find_label(explore_view, "existing videos found. Download now, or leave for later?")

def test_selected_videos_in_backfill_dialog_are_sent_to_the_controller(explore_view, fake_explore_controller):
    items = get_item()
    truncated = False

    open_backfill(explore_view, items, truncated)
    
    selected_ids = set(['WIayvGE-NJs', 'gNzVt-LpoJ0', '4y1tSj1eUv8', 'uKM92HgnXh8'])
    for item_id in selected_ids:
        tick_item(explore_view, item_id)
    
    fake_explore_controller.finish_watch.return_value = None
    find_button(explore_view, "Confirm").invoke()

    fake_explore_controller.finish_watch.assert_called_once_with(selected_ids)

def test_select_all_videos_in_backfill_dialog_are_sent_to_the_controller(explore_view, fake_explore_controller):
    items = get_item()
    truncated = False

    open_backfill(explore_view, items, truncated)

    selected_ids=set(['WIayvGE-NJs', '5pUEFry7z14', 'gNzVt-LpoJ0', 'sdWuGCcpqK8', '9VhvdQ8ZvIU', '4y1tSj1eUv8', 'cRgvfvES0ZU', 'uKM92HgnXh8', 'yd3Uw0nrWyM'])

    fake_explore_controller.finish_watch.return_value = None
    find_checkboxes(explore_view, "Select All").toggle()
    find_button(explore_view, "Confirm").invoke()

    fake_explore_controller.finish_watch.assert_called_once_with(selected_ids)


def test_no_videos_selected_in_backfill_dialog_are_sent_to_the_controller(explore_view, fake_explore_controller):
    items = get_item()
    truncated = False

    open_backfill(explore_view, items, truncated)
    
    fake_explore_controller.finish_watch.return_value = None
    find_button(explore_view, "Confirm").invoke()

    selected_ids = set()
    fake_explore_controller.finish_watch.assert_called_once_with(selected_ids)

def test_skip_backfill_dialog_and_making_it_watch_only(explore_view, fake_explore_controller):
    items = get_item()
    truncated = False

    open_backfill(explore_view, items, truncated)

    fake_explore_controller.finish_watch.return_value = None
    find_button(explore_view, "Skip").invoke()
    
    selected_ids = set()
    fake_explore_controller.finish_watch.assert_called_once_with(selected_ids)

# Watchlist Tests
def test_saved_watch_is_shown_in_the_sidebar(explore_view, fake_explore_controller, tmp_path):
    section_1 = get_section_config(tmp_path, section_config_1=True)
    section_2 = get_section_config(tmp_path, section_config_2=True)

    fake_explore_controller.get_watches.side_effect = lambda is_active: [section_1, section_2] if is_active else []
    fake_explore_controller.get_new_item_counts.return_value = {}

    refresh_watch_list(explore_view)

    assert find_label(explore_view, "Avenged Sevenfold - Releases")
    assert find_label(explore_view, "KoRn - Releases")

def test_pressing_pause_pauses_that_watch(explore_view, fake_explore_controller, tmp_path):
    section_1 = get_section_config(tmp_path, section_config_1=True)
    section_2 = get_section_config(tmp_path, section_config_2=True)

    fake_explore_controller.get_watches.side_effect = lambda is_active: [section_1, section_2] if is_active else []
    fake_explore_controller.get_new_item_counts.return_value = {}
    refresh_watch_list(explore_view)

    fake_explore_controller.set_watch_paused.return_value = True
    korn_row = find_label(explore_view, "KoRn - Releases").master
    find_button(korn_row, "⏸").invoke()
    
    fake_explore_controller.set_watch_paused.assert_called_once_with(section_2["section_url"], True)

def test_confirming_remove_removes_that_watch(explore_view, fake_explore_controller, tmp_path, monkeypatch):
    section_1 = get_section_config(tmp_path, section_config_1=True)
    section_2 = get_section_config(tmp_path, section_config_2=True)

    fake_explore_controller.get_watches.side_effect = lambda is_active: [section_1, section_2] if is_active else []
    fake_explore_controller.get_new_item_counts.return_value = {}
    refresh_watch_list(explore_view)

    monkeypatch.setattr("view.explorer_view.messagebox.askyesno", lambda *args, **kwargs: True)
    fake_explore_controller.remove_watch.return_value = True

    korn_row = find_label(explore_view, "KoRn - Releases").master
    find_button(korn_row, "🗑").invoke()

    fake_explore_controller.remove_watch.assert_called_once_with(section_2["section_url"])

def test_new_videos_count_is_shown_as_a_badge(explore_view, fake_explore_controller, tmp_path):
    section_1 = get_section_config(tmp_path, section_config_1=True)
    section_2 = get_section_config(tmp_path, section_config_2=True)

    fake_explore_controller.get_watches.side_effect = lambda is_active: [section_1, section_2] if is_active else []
    fake_explore_controller.get_new_item_counts.return_value = {section_1["section_url"]: 7}
    refresh_watch_list(explore_view)

    assert find_button(explore_view, "7")

def test_pressing_download_on_new_items_queues_only_the_ticked_ones(explore_view, fake_explore_controller, tmp_path):
    section = get_section_config(tmp_path, section_config_1=True)
    items = get_item()[:2]

    on_new_items = fake_explore_controller.set_on_new_items_callback.call_args.args[0]
    on_new_items(section, items)

    tick_item(explore_view, items[0]["id"])
    find_button(explore_view, "Download").invoke()

    all_ids = [item["id"] for item in items]
    fake_explore_controller.resolve_new_items.assert_called_once_with(
        section["section_url"], all_ids, {items[0]["id"]}
    )

def test_editing_a_watch_opens_with_its_saved_values_and_saves_them(explore_view, fake_explore_controller, tmp_path):
    section = {**get_section_config(tmp_path, section_config_1=True), "poll_interval_min": 70}

    fake_explore_controller.get_watches.side_effect = lambda is_active: [section] if is_active else []
    fake_explore_controller.get_new_item_counts.return_value = {}
    refresh_watch_list(explore_view)

    fake_explore_controller.update_watch.return_value = None
    row = find_label(explore_view, "Avenged Sevenfold - Releases").master
    find_button(row, "✎").invoke()
    find_button(explore_view, "Save").invoke()

    fake_explore_controller.update_watch.assert_called_once_with(
        section["section_url"], "Avenged Sevenfold - Releases", section["destination_path"], False, 70, "mp3", "192 kbps"
    )

## Helper
def fill_form(view, folder="C:/music"):
    find_entry(view, "destination").insert(0, folder)

def search(explore_view, text="Hail To The King"):
    search_entry = find_entry(explore_view, "Search YouTube")
    search_entry.insert(0, text)

def search_to_section(explore_view, fake_explore_controller):
    search(explore_view)

    find_button(explore_view, "🔍").invoke()

    batch = get_batch(batch_1=True)
    has_more = False

    results_ready = fake_explore_controller.search.call_args.kwargs['on_results']
    results_ready(batch, has_more)

    channel_name = "Avenged Sevenfold"
    channel_url = "https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g"

    click_channel(explore_view, channel_url, channel_name)

    sections = get_section()
    on_ready = fake_explore_controller.browse_channel.call_args.kwargs["on_ready"]
    on_ready(sections)

def click_channel(view, url, name):
    view._on_channel_clicked(url, name)

def right_click_download(view, item_data):
    view._on_download_clicked(item_data)

def add_section_to_watchlist(view):
    view._on_add_section_to_watchlist()

def refresh_watch_list(view):
    view._refresh_watchlist()

def open_backfill(view, items, truncated):
    view._open_backfill_dialog(items, truncated)

def tick_item(view, item_id):
    dialog = next(w for w in view.winfo_children() if isinstance(w, BackFillDialog))
    dialog._set_checked(item_id, True)

def get_batch(batch_1=False, batch_2=False):
    if batch_1:
        return [
        {'id': 'DelhLppPSxY', 'title': 'Avenged Sevenfold - Hail To The King [Official Music Video]', 'channel': 'Avenged Sevenfold', 'channel_url': 'https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g', 'duration': 314, 'thumbnail_url': 'https://i.ytimg.com/vi/DelhLppPSxY/hq720.jpg?sqp=-oaymwEcCNAFEJQDSFXyq4qpAw4IARUAAIhCGAFwAcABBg==&rs=AOn4CLAXuEIusMp4lbtfCn7UfTP9r-2YyQ', 'url': 'https://www.youtube.com/watch?v=DelhLppPSxY'}, 
        {'id': 'pfdVqF8YJbY', 'title': 'Avenged Sevenfold - Hail to the King / Lyrics', 'channel': 'MOSHPIT', 'channel_url': 'https://www.youtube.com/channel/UCsK_UsOP41Tx79WsVHL0E2A', 'duration': 305, 'thumbnail_url': 'https://i.ytimg.com/vi/pfdVqF8YJbY/hq720.jpg?sqp=-oaymwEcCNAFEJQDSFXyq4qpAw4IARUAAIhCGAFwAcABBg==&rs=AOn4CLCeQmisno3ZxPC0AjDI95zI1K6ePA', 'url': 'https://www.youtube.com/watch?v=pfdVqF8YJbY'}, 
        {'id': 'liZXofwkePE', 'title': 'Avenged Sevenfold  Hail to the King', 'channel': 'Tomas M', 'channel_url': 'https://www.youtube.com/channel/UCYMg7yfbu--xKbFqU-R9Pvw', 'duration': 305, 'thumbnail_url': 'https://i.ytimg.com/vi/liZXofwkePE/hqdefault.jpg?sqp=-oaymwE2COADEI4CSFXyq4qpAygIARUAAIhCGAFwAcABBvABAfgB_gSAAuADigIMCAAQARhlIGUoZTAP&rs=AOn4CLDjM4pInd0KiYY2cejsyFYsz3RhSw', 'url': 'https://www.youtube.com/watch?v=liZXofwkePE'}, 
        {'id': 'PI-dpqOa3rk', 'title': 'Avenged Sevenfold - Hail To The King (Live At The GRAMMY Museum®)', 'channel': 'Avenged Sevenfold', 'channel_url': 'https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g', 'duration': 356, 'thumbnail_url': 'https://i.ytimg.com/vi/PI-dpqOa3rk/hq720.jpg?sqp=-oaymwEcCNAFEJQDSFXyq4qpAw4IARUAAIhCGAFwAcABBg==&rs=AOn4CLAdIEqVC_xjI1A3DEyOgGEVOmDOMw', 'url': 'https://www.youtube.com/watch?v=PI-dpqOa3rk'}, 
        {'id': 'iGefD3gBlBY', 'title': 'Avenged Sevenfold - Hail to the King (KROQ Fright Night) [Live]', 'channel': 'Avenged Sevenfold', 'channel_url': 'https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g', 'duration': 327, 'thumbnail_url': 'https://i.ytimg.com/vi/iGefD3gBlBY/hq720.jpg?sqp=-oaymwEcCNAFEJQDSFXyq4qpAw4IARUAAIhCGAFwAcABBg==&rs=AOn4CLAsg17n8btDznwte8Ah_hxwxTXdvw', 'url': 'https://www.youtube.com/watch?v=iGefD3gBlBY'}, 
        {'id': 'rB0eItAUUnU', 'title': 'Avenged Sevenfold - Hail To The King (Full Album)', 'channel': 'Rock Solid Records', 'channel_url': 'https://www.youtube.com/channel/UClST1VvoC9ElRmK4XCfJ0QA', 'duration': 3505, 'thumbnail_url': 'https://i.ytimg.com/vi/rB0eItAUUnU/hq720.jpg?sqp=-oaymwEcCNAFEJQDSFXyq4qpAw4IARUAAIhCGAFwAcABBg==&rs=AOn4CLBevcvhNN0fdgJ5zNGW0ztydLN_zw', 'url': 'https://www.youtube.com/watch?v=rB0eItAUUnU'}, 
        {'id': 'iU9YM1Lfvt8', 'title': 'Avenged Sevenfold - Hail to the King (Audio)', 'channel': 'Avenged Sevenfold', 'channel_url': 'https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g', 'duration': 306, 'thumbnail_url': 'https://i.ytimg.com/vi/iU9YM1Lfvt8/hq720.jpg?sqp=-oaymwEcCNAFEJQDSFXyq4qpAw4IARUAAIhCGAFwAcABBg==&rs=AOn4CLDOT3aiJvmzapnTAu99apC2-27AwQ', 'url': 'https://www.youtube.com/watch?v=iU9YM1Lfvt8'}, 
        {'id': '9HAbDkbhFM0', 'title': '[HD] Avenged Sevenfold - Hail To The King [Live] [Pinkpop 2014]', 'channel': 'Kenneth Weeks', 'channel_url': 'https://www.youtube.com/channel/UCJ38Tmut1NFqPrlFKzDZnQw', 'duration': 392, 'thumbnail_url': 'https://i.ytimg.com/vi/9HAbDkbhFM0/hq720.jpg?sqp=-oaymwE2CNAFEJQDSFXyq4qpAygIARUAAIhCGAFwAcABBvABAfgB_gmAAtAFigIMCAAQARhFID8ofzAP&rs=AOn4CLDo6B-DOnFrkiGlPRRjs2W86fQu0A', 'url': 'https://www.youtube.com/watch?v=9HAbDkbhFM0'}
    ]

    if batch_2:
        return [
        {'id': '9HAbDkbhFM0', 'title': '[HD] Avenged Sevenfold - Hail To The King [Live] [Pinkpop 2014]', 'channel': 'Kenneth Weeks', 'channel_url': 'https://www.youtube.com/channel/UCJ38Tmut1NFqPrlFKzDZnQw', 'duration': 392, 'thumbnail_url': 'https://i.ytimg.com/vi/9HAbDkbhFM0/hq720.jpg?sqp=-oaymwE2CNAFEJQDSFXyq4qpAygIARUAAIhCGAFwAcABBvABAfgB_gmAAtAFigIMCAAQARhFID8ofzAP&rs=AOn4CLDo6B-DOnFrkiGlPRRjs2W86fQu0A', 'url': 'https://www.youtube.com/watch?v=9HAbDkbhFM0'}, 
        {'id': 'Lh0cfG_lWXo', 'title': 'Avenged Sevenfold - Hail to the King (Lyrics)', 'channel': 'AZELyrics', 'channel_url': 'https://www.youtube.com/channel/UCAP8QfrrUm6hDF4I1SnP5Lg', 'duration': 307, 'thumbnail_url': 'https://i.ytimg.com/vi/Lh0cfG_lWXo/hq720.jpg?sqp=-oaymwE2CNAFEJQDSFXyq4qpAygIARUAAIhCGAFwAcABBvABAfgB_gmAAtAFigIMCAAQARheICoofzAP&rs=AOn4CLCDpAis3hj7t1qP7r4EW0QowvPgew', 'url': 'https://www.youtube.com/watch?v=Lh0cfG_lWXo'}, 
        {'id': 'Ex8rd-joLpU', 'title': 'Meruem AMV - Hail to the King', 'channel': 'William Yancey', 'channel_url': 'https://www.youtube.com/channel/UCabXfY44aPo-etgfaq5Rznw', 'duration': 305, 'thumbnail_url': 'https://i.ytimg.com/vi/Ex8rd-joLpU/hq720.jpg?sqp=-oaymwE2CNAFEJQDSFXyq4qpAygIARUAAIhCGAFwAcABBvABAfgB_gmAAtAFigIMCAAQARhHIEgoWTAP&rs=AOn4CLC8rCSoI2b2FU5AoH2gmWszoo1lpA', 'url': 'https://www.youtube.com/watch?v=Ex8rd-joLpU'}, 
        {'id': 'uCqpmk6MHSI', 'title': 'Avenged Sevenfold - Hail To The King | Cover by Ayla Chan (Lyric Video)', 'channel': 'Ayla - Chan Music', 'channel_url': 'https://www.youtube.com/channel/UCjKi2FO3Dvl5VYDLPcS0a0w', 'duration': 257, 'thumbnail_url': 'https://i.ytimg.com/vi/uCqpmk6MHSI/hq720.jpg?sqp=-oaymwEcCNAFEJQDSFXyq4qpAw4IARUAAIhCGAFwAcABBg==&rs=AOn4CLApoYH4PTXwC4eITx-8Gw9SQNisZw', 'url': 'https://www.youtube.com/watch?v=uCqpmk6MHSI'}, 
        {'id': 'Rl_Gob1lpsk', 'title': 'Avenged Sevenfold - Hail to the King - Guitar Tab | Lesson | Cover | Tutorial', 'channel': 'Mr. Tabs', 'channel_url': 'https://www.youtube.com/channel/UC_cm0YPagB8p2nXd8Z8Y_TA', 'duration': 306, 'thumbnail_url': 'https://i.ytimg.com/vi/Rl_Gob1lpsk/hq720.jpg?sqp=-oaymwEcCNAFEJQDSFXyq4qpAw4IARUAAIhCGAFwAcABBg==&rs=AOn4CLDxnMLTxo-LoTUBQwclT237298t0w', 'url': 'https://www.youtube.com/watch?v=Rl_Gob1lpsk'}, 
        {'id': 'q6Ohqvx_Ev0', 'title': 'Avenged Sevenfold - Hail to the King / Lyrics', 'channel': 'MOSHPIT', 'channel_url': 'https://www.youtube.com/channel/UCsK_UsOP41Tx79WsVHL0E2A', 'duration': 306, 'thumbnail_url': 'https://i.ytimg.com/vi/q6Ohqvx_Ev0/hq720.jpg?sqp=-oaymwEcCNAFEJQDSFXyq4qpAw4IARUAAIhCGAFwAcABBg==&rs=AOn4CLCcqsgWMEI0k8S3Sr4v1yxBVqnw5Q', 'url': 'https://www.youtube.com/watch?v=q6Ohqvx_Ev0'}, 
        {'id': 'bz-bh8AGyHk', 'title': 'Hail To The King (2013) - Avenged Sevenfold (New album)', 'channel': 'SeizeTheDayAway', 'channel_url': 'https://www.youtube.com/channel/UClUd9UD8V-Edq6X5pBhJbzg', 'duration': 305, 'thumbnail_url': 'https://i.ytimg.com/vi/bz-bh8AGyHk/hq720.jpg?sqp=-oaymwE2CNAFEJQDSFXyq4qpAygIARUAAIhCGAFwAcABBvABAfgB_gmAAtAFigIMCAAQARhlIGUoZTAP&rs=AOn4CLDXCYUvy-B0PjUPcXT0u7tMKfjGow', 'url': 'https://www.youtube.com/watch?v=bz-bh8AGyHk'}, 
        {'id': 'Py0mT0gg0Sw', 'title': 'Avenged Sevenfold - Hail to the King (band cover + tabs)', 'channel': 'Xplore Yesterday', 'channel_url': 'https://www.youtube.com/channel/UCE-y87k_kVeZBO5405vc9_g', 'duration': 319, 'thumbnail_url': 'https://i.ytimg.com/vi/Py0mT0gg0Sw/hq720.jpg?sqp=-oaymwEcCNAFEJQDSFXyq4qpAw4IARUAAIhCGAFwAcABBg==&rs=AOn4CLA-ECrvwp0qmaSIJsWewGnBcDlz8Q', 'url': 'https://www.youtube.com/watch?v=Py0mT0gg0Sw'}
    ]

def get_section():
    return [
        {'title': 'Videos', 'url': 'https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g/videos'}, 
        {'title': 'Shorts', 'url': 'https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g/shorts'}, 
        {'title': 'Live', 'url': 'https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g/streams'},
        {'title': 'Releases', 'url': 'https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g/releases'},
        {'title': 'Playlists', 'url': 'https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g/playlists'}
    ]

def get_item():
    return [
        {'type': 'video', 'id': 'WIayvGE-NJs', 'title': 'Avenged Sevenfold: The Stage Album 10 Years Later With M. Shadows and Ryan Downey', 'duration': 3456, 'url': 'https://www.youtube.com/watch?v=WIayvGE-NJs'}, 
        {'type': 'video', 'id': '5pUEFry7z14', 'title': 'Avenged Sevenfold - Rock in Rio 2026 Recap', 'duration': 85, 'url': 'https://www.youtube.com/watch?v=5pUEFry7z14'}, 
        {'type': 'video', 'id': 'gNzVt-LpoJ0', 'title': 'STATICA - ASHES (Official Lyric Video)', 'duration': 352, 'url': 'https://www.youtube.com/watch?v=gNzVt-LpoJ0'}, 
        {'type': 'video', 'id': 'sdWuGCcpqK8', 'title': 'STATICA - REJOICE (Official Lyric Video)', 'duration': 263, 'url': 'https://www.youtube.com/watch?v=sdWuGCcpqK8'}, 
        {'type': 'video', 'id': '9VhvdQ8ZvIU', 'title': 'STATICA - STATICA (Official Lyric Video)', 'duration': 335, 'url': 'https://www.youtube.com/watch?v=9VhvdQ8ZvIU'}, 
        {'type': 'video', 'id': '4y1tSj1eUv8', 'title': 'STATICA - LIGHTS (Official Lyric Video)', 'duration': 139, 'url': 'https://www.youtube.com/watch?v=4y1tSj1eUv8'}, 
        {'type': 'video', 'id': 'cRgvfvES0ZU', 'title': 'STATICA - STATICA (Official Video)', 'duration': 357, 'url': 'https://www.youtube.com/watch?v=cRgvfvES0ZU'}, 
        {'type': 'video', 'id': 'uKM92HgnXh8', 'title': 'Avenged Sevenfold - Mexico City 2026', 'duration': 91, 'url': 'https://www.youtube.com/watch?v=uKM92HgnXh8'}, 
        {'type': 'video', 'id': 'yd3Uw0nrWyM', 'title': 'Avenged Sevenfold - Magic (Official Lyric Video)', 'duration': 223, 'url': 'https://www.youtube.com/watch?v=yd3Uw0nrWyM'}, 
    ]

def get_section_config(tmp_path, section_config_1 = False, section_config_2 = False):
    if section_config_1:
        return {
            'section_url': 'https://www.youtube.com/channel/UCFcqi7MrlzIp9RMTtUlxE8g/releases', 
            'section_name': 'Avenged Sevenfold - Releases', 
            'destination_path': f'{tmp_path}/Avenged Sevenfold', 
            'auto_download': False, 
            'poll_interval': 1440, 
            'mode': 'mp3', 
            'quality': '192 kbps'
        } 

    if section_config_2:
        return {
            'section_url': 'https://www.youtube.com/channel/UC6ly_u2ufiHGpYzC_28-8zw/releases', 
            'section_name': 'KoRn - Releases', 
            'destination_path': f'{tmp_path}/KoRn', 
            'auto_download': False, 
            'poll_interval': 1440, 
            'mode': 'mp3', 
            'quality': '192 kbps'
            }    