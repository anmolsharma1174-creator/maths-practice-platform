from history import save_history, load_history


def test_save_then_load_gives_same_list(tmp_path):
    path = tmp_path / "history.json"
    messages = [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "Hello!"},
    ]

    save_history(messages, path)
    loaded = load_history(path)

    assert loaded == messages


def test_missing_file_gives_empty_list(tmp_path):
    path = tmp_path / "missing.json"     # never created

    loaded = load_history(path)

    assert loaded == []


def test_damaged_file_gives_empty_list(tmp_path):
    path = tmp_path / "history.json"
    path.write_text("not json")           # a file that isn't valid JSON

    loaded = load_history(path)

    assert loaded == []