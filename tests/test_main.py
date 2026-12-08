import pytest

from mythology_studio.main import main


def test_help_is_available(capsys) -> None:
    with pytest.raises(SystemExit) as error:
        main(["--help"])
    assert error.value.code == 0
    assert "check" in capsys.readouterr().out
