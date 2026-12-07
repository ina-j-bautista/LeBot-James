from forecaster.cli import main


def test_cli_no_args_prints_help(capsys):
    assert main([]) == 0
    assert "forecaster" in capsys.readouterr().out
