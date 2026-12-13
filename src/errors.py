"""Диагностическое исключение транслятора."""


class ConfigSyntaxError(Exception):
    """Синтаксическая или семантическая ошибка с координатами."""

    def __init__(self, message, line, col):
        """Создать ошибку с текстом и позицией во входном тексте."""
        self.message = message
        self.line = line
        self.col = col
        super().__init__(self.format_message())

    def format_message(self):
        """Вернуть сообщение вида 'Строка N, столбец M: текст'."""
        return f"Строка {self.line}, столбец {self.col}: {self.message}"
