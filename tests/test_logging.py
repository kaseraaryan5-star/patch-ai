from patch_ai.logging_config import get_logger


def test_get_logger_returns_named_logger():
    logger = get_logger("patch_ai.test")
    assert logger.name == "patch_ai.test"
    assert logger.handlers