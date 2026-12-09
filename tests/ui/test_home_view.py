import pytest
from view.home_view import HomeView
import customtkinter

@pytest.fixture
def home_view(tk_root, immediate_dispatcher, fake_download_controller, fake_folder_controller):
    view = HomeView(tk_root)
    view.set_thread_dispatcher(immediate_dispatcher)
    view.set_controllers(fake_download_controller, fake_folder_controller)
    yield view
    view.destroy()

## Tests
def test_pressing_download_sends_url_folder_mode_and_quality(home_view, fake_download_controller):
    fill_form(home_view)
    find_button(home_view, "Download").invoke()

    sent = fake_download_controller.download_requested.call_args
    assert sent.args[0] == {'url': 'https://youtu.be/abc', 'path': 'C:/music', 'mode': 'mp3', 'quality': '192 kbps'}

def test_refused_download_does_not_save_the_folder(home_view, fake_download_controller, fake_folder_controller):
    fake_download_controller.download_requested.return_value = None # Delibertaly send None back when download is pressed to signify failure

    fill_form(home_view)
    find_button(home_view, "Download").invoke()

    fake_download_controller.download_requested.assert_called_once()
    fake_folder_controller.store_destination_path.assert_not_called()

def test_accepted_download_saves_the_folder(home_view, fake_folder_controller):
    fill_form(home_view)
    find_button(home_view, "Download").invoke()

    fake_folder_controller.store_destination_path.assert_called_once_with("C:/music")

def test_choosing_mp4_sends_mp4_and_the_first_video_quality(home_view, fake_download_controller):
    fill_form(home_view)

    find_button(home_view, "Mp4").invoke()
    find_button(home_view, "Download").invoke()

    fake_download_controller.download_requested.assert_called_once()
    sent = fake_download_controller.download_requested.call_args

    assert sent.args[0]["mode"] == 'mp4'
    assert sent.args[0]["quality"] == '360p'

def test_cancel_cancels_the_job_that_the_controller_returned(home_view, fake_download_controller):
    job = object()

    fake_download_controller.download_requested.return_value = job

    fill_form(home_view)
    find_button(home_view, "Download").invoke()

    fake_download_controller.download_requested.assert_called_once()

    find_button(home_view, "Cancel").invoke()
    fake_download_controller.cancel_download.assert_called_once_with(job)

def test_download_cannot_be_started_twice_while_one_is_running(home_view, fake_download_controller):
    fill_form(home_view)
    find_button(home_view, "Download").invoke()

    enable_download = fake_download_controller.download_requested.call_args.args[3]
    enable_download(False)

    find_button(home_view, "Download").invoke()

    assert fake_download_controller.download_requested.call_count == 1

def test_status_reported_by_the_controller_is_shown_to_the_user(home_view, fake_download_controller):
    fill_form(home_view)
    find_button(home_view, "Download").invoke()

    fake_download_controller.download_requested.assert_called_once()
    update_status = fake_download_controller.download_requested.call_args.args[6]

    update_status("Downloading: 20%") # Any text

    assert find_label(home_view, "Downloading: 20%")

## Helpers
def find_all(widget, kind):
    found = []
    for child in widget.winfo_children():
        if isinstance(child, kind):
            found.append(child)
        found.extend(find_all(child, kind))     # look inside this child too
    return found

def find_entry(root, placeholder_part):
    for entry in find_all(root, customtkinter.CTkEntry):
        if placeholder_part in entry.cget("placeholder_text"):
            return entry
    raise AssertionError(f"no entry with placeholder containing {placeholder_part!r}")

def find_button(root, text_part):
    for button in find_all(root, customtkinter.CTkButton):
        if text_part in button.cget("text"):
            return button
    raise AssertionError(f"no button with text containing {text_part!r}")

def find_label(root, text_part):
    for label in find_all(root, customtkinter.CTkLabel):
        if text_part in label.cget("text"):
            return label
    raise AssertionError(f"no label with text containing {text_part!r}")

def fill_form(view, url="https://youtu.be/abc", folder="C:/music"):
    find_entry(view, "URL").insert(0, url)
    find_entry(view, "destination").insert(0, folder)
