from chatbot import handle_command


def test_clear_empties_the_list(tmp_path):
    path = tmp_path / "history.json"
    messages = [{"role": "user", "content": "hi"}]

    keep_going = handle_command("/clear", messages, path)

    assert messages == []          # the SAME list was emptied (catches messages = [])
    assert keep_going is True


def test_quit_returns_false_and_saves(tmp_path):
    path = tmp_path / "history.json"
    messages = [{"role": "user", "content": "hi"}]

    keep_going = handle_command("/quit", messages, path)

    assert keep_going is False     # tells main() to stop
    assert path.exists()           # the history file was written


def test_history_and_unknown_keep_chatting(tmp_path):
    path = tmp_path / "history.json"
    messages = []

    assert handle_command("/history", messages, path) is True
    assert handle_command("/hello", messages, path) is True