import logging
import sys
import os


class ColorFormatter(logging.Formatter):
    GREY = '\033[90m'
    WHITE = '\033[97m'
    RESET = '\033[0m'

    LEVEL_COLORS = {
        'DEBUG': '\033[36m',
        'INFO': '\033[32m',
        'WARNING': '\033[33m',
        'ERROR': '\033[31m',
        'CRITICAL': '\033[1;41m',
    }

    def format(self, record):
        original_levelname = record.levelname

        level_color = self.LEVEL_COLORS.get(record.levelname, '')
        record.levelname = f"{level_color}{record.levelname}{self.RESET}"

        grey_fmt = logging.Formatter(f"{self.GREY}%(asctime)s: %(filename)s:{self.RESET}")
        grey_part = grey_fmt.format(record)
        level_part = record.levelname
        message_part = f"{self.WHITE}{record.getMessage()}{self.RESET}"

        record.levelname = original_levelname

        result = f"{grey_part} {level_part}: {message_part}"

        if record.exc_info:
            if not record.exc_text:
                record.exc_text = self.formatException(record.exc_info)
        if record.exc_text:
            result = result + "\n" + record.exc_text
        if record.stack_info:
            result = result + "\n" + self.formatStack(record.stack_info)

        return result


def get_handler():

    if os.getpid() == 1:
        serial_out = open(
            "/dev/ttyS0", "w", buffering=1,
            encoding="utf-8", errors="replace"
        )
        handler = logging.StreamHandler(serial_out)
    else:
        handler = logging.StreamHandler(sys.stdout)

    handler.setFormatter(ColorFormatter())

    return handler
