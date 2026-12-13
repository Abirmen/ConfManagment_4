"""Синтаксический анализатор и вычислитель констант варианта 2."""

from constants import (
    KIND_ARROW,
    KIND_ASSIGN,
    KIND_COMMA,
    KIND_DOT,
    KIND_EOF,
    KIND_LBRACE,
    KIND_LBRACKET,
    KIND_LPAREN,
    KIND_NAME,
    KIND_NUMBER,
    KIND_PIPE,
    KIND_PLUS,
    KIND_RBRACE,
    KIND_RBRACKET,
    KIND_RPAREN,
    KIND_SEMICOLON,
    KIND_STRING,
    KIND_VAR,
    MIN_FUNCTION_NAME,
    ONE,
    OP_MIN,
    OP_NUMBER,
    OP_PLUS,
    OP_REFERENCE,
    OP_STRING,
    TWO,
    ZERO,
)
from errors import ConfigSyntaxError

MESSAGE_DUPLICATE_CONSTANT = "Константа уже объявлена"
MESSAGE_DUPLICATE_KEY = "Ключ уже присутствует в словаре"
MESSAGE_MIN_TYPES = "Функция min() применима только к двум числам"
MESSAGE_NOT_ENOUGH_OPERANDS = "Недостаточно операндов в выражении"
MESSAGE_STACK_RESIDUE = "В выражении остались лишние значения"
MESSAGE_SUM_TYPES = "Сложение применимо к двум числам или двум строкам"
MESSAGE_UNDEFINED_CONSTANT = "Необъявленная константа"
MESSAGE_UNCLOSED_POSTFIX = "Незакрытое постфиксное выражение"


class Parser:
    """Разбирает токены и вычисляет константы этапа трансляции."""

    def __init__(self, tokens):
        """Сохранить токены и подготовить таблицу констант."""
        self._tokens = tokens
        self._index = ZERO
        self._constants = {}

    @property
    def _current(self):
        """Вернуть текущий токен."""
        return self._tokens[self._index]

    def parse(self):
        """Разобрать весь текст и вернуть список верхних значений."""
        values = []
        while self._current.kind != KIND_EOF:
            if self._current.kind == KIND_VAR:
                self._parse_constant()
            else:
                values.append(self._parse_value())
        return values

    def _advance(self):
        """Перейти к следующему токену и вернуть предыдущий."""
        token = self._current
        if self._index < len(self._tokens) - ONE:
            self._index += ONE
        return token

    def _peek_kind(self, offset):
        """Вернуть тип токена со сдвигом offset от текущего."""
        index = self._index + offset
        if index >= len(self._tokens):
            return KIND_EOF
        return self._tokens[index].kind

    def _describe(self, token):
        """Кратко описать токен для текста ошибки."""
        if token.kind == KIND_EOF:
            return "конец файла"
        return f"'{token.value}'"

    def _error(self, message, token):
        """Создать ошибку с координатами указанного токена."""
        return ConfigSyntaxError(message, token.line, token.col)

    def _unexpected(self, expected):
        """Создать ошибку о неожиданном текущем токене."""
        token = self._current
        message = f"Ожидалось {expected}, получено {self._describe(token)}"
        return self._error(message, token)

    def _expect(self, kind, description):
        """Проверить тип текущего токена и перейти к следующему."""
        token = self._current
        if token.kind != kind:
            raise self._unexpected(description)
        self._advance()
        return token

    def _parse_constant(self):
        """Разобрать объявление var имя := значение;."""
        self._advance()
        name = self._expect(KIND_NAME, "имя константы")
        self._expect(KIND_ASSIGN, "':='")
        value = self._parse_value()
        self._expect(KIND_SEMICOLON, "';'")
        self._declare(name, value)

    def _declare(self, name, value):
        """Сохранить константу в таблице или сообщить о повторе."""
        if name.value in self._constants:
            raise self._error(MESSAGE_DUPLICATE_CONSTANT, name)
        self._constants[name.value] = value

    def _parse_value(self):
        """Разобрать одно значение языка."""
        token = self._current
        if token.kind == KIND_NUMBER:
            self._advance()
            return int(token.value)
        if token.kind == KIND_STRING:
            self._advance()
            return token.value
        if token.kind == KIND_LBRACE:
            return self._parse_array()
        if token.kind == KIND_LBRACKET:
            return self._parse_dictionary()
        if token.kind == KIND_PIPE:
            return self._parse_postfix()
        raise self._unexpected("значение")

    def _parse_array(self):
        """Разобрать массив { значение. значение. }."""
        self._expect(KIND_LBRACE, "'{'")
        items = []
        while self._current.kind != KIND_RBRACE:
            items.append(self._parse_value())
            if self._current.kind != KIND_DOT:
                break
            self._advance()
        self._expect(KIND_RBRACE, "'.' или '}'")
        return items

    def _parse_dictionary(self):
        """Разобрать словарь [ имя => значение, ... ]."""
        self._expect(KIND_LBRACKET, "'['")
        entries = {}
        while self._current.kind != KIND_RBRACKET:
            name = self._expect(KIND_NAME, "имя ключа")
            self._expect(KIND_ARROW, "'=>'")
            self._add_entry(entries, name, self._parse_value())
            if self._current.kind != KIND_COMMA:
                break
            self._advance()
        self._expect(KIND_RBRACKET, "',' или ']'")
        return entries

    def _add_entry(self, entries, name, value):
        """Добавить пару в словарь с проверкой уникальности ключа."""
        if name.value in entries:
            raise self._error(MESSAGE_DUPLICATE_KEY, name)
        entries[name.value] = value

    def _parse_postfix(self):
        """Разобрать и вычислить постфиксное выражение | ... |."""
        opening = self._expect(KIND_PIPE, "'|'")
        operations = []
        while self._current.kind not in (KIND_PIPE, KIND_EOF):
            operations.append(self._parse_operation())
        if self._current.kind != KIND_PIPE:
            raise self._error(MESSAGE_UNCLOSED_POSTFIX, opening)
        self._advance()
        return self._evaluate(operations, opening)

    def _parse_operation(self):
        """Разобрать один операнд или оператор постфиксной записи."""
        token = self._current
        if token.kind == KIND_NUMBER:
            self._advance()
            return (OP_NUMBER, int(token.value), token)
        if token.kind == KIND_STRING:
            self._advance()
            return (OP_STRING, token.value, token)
        if token.kind == KIND_NAME and self._is_min_call():
            return self._parse_minimum_call()
        if token.kind == KIND_NAME:
            self._advance()
            return (OP_REFERENCE, token.value, token)
        if token.kind == KIND_PLUS:
            self._advance()
            return (OP_PLUS, token.value, token)
        raise self._unexpected("операнд или операцию")

    def _is_min_call(self):
        """Проверить, что текущее имя открывает вызов min()."""
        if self._current.value != MIN_FUNCTION_NAME:
            return False
        return self._peek_kind(ONE) == KIND_LPAREN

    def _parse_minimum_call(self):
        """Разобрать вызов функции min()."""
        token = self._advance()
        self._expect(KIND_LPAREN, "'('")
        self._expect(KIND_RPAREN, "')'")
        return (OP_MIN, token.value, token)

    def _evaluate(self, operations, opening):
        """Вычислить постфиксное выражение на стеке значений."""
        stack = []
        for kind, value, token in operations:
            self._run_operation(stack, kind, value, token)
        if len(stack) != ONE:
            raise self._error(MESSAGE_STACK_RESIDUE, opening)
        return stack[ZERO]

    def _run_operation(self, stack, kind, value, token):
        """Применить одну операцию к стеку вычислений."""
        if kind in (OP_NUMBER, OP_STRING):
            stack.append(value)
        elif kind == OP_REFERENCE:
            stack.append(self._lookup(value, token))
        elif kind == OP_PLUS:
            self._push_sum(stack, token)
        else:
            self._push_minimum(stack, token)

    def _lookup(self, name, token):
        """Вернуть значение объявленной константы по имени."""
        if name not in self._constants:
            message = f"{MESSAGE_UNDEFINED_CONSTANT} '{name}'"
            raise self._error(message, token)
        return self._constants[name]

    def _pop_pair(self, stack, token):
        """Снять два верхних значения стека."""
        if len(stack) < TWO:
            raise self._error(MESSAGE_NOT_ENOUGH_OPERANDS, token)
        right = stack.pop()
        left = stack.pop()
        return right, left

    def _push_sum(self, stack, token):
        """Сложить два верхних значения и положить результат."""
        right, left = self._pop_pair(stack, token)
        if isinstance(left, int) and isinstance(right, int):
            stack.append(left + right)
            return
        if isinstance(left, str) and isinstance(right, str):
            stack.append(left + right)
            return
        raise self._error(MESSAGE_SUM_TYPES, token)

    def _push_minimum(self, stack, token):
        """Вычислить минимум двух чисел и положить результат."""
        right, left = self._pop_pair(stack, token)
        if not isinstance(left, int) or not isinstance(right, int):
            raise self._error(MESSAGE_MIN_TYPES, token)
        stack.append(min(left, right))
