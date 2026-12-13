"""Сериализация вычисленных значений в отформатированный XML."""

from xml.etree import ElementTree

from constants import (
    XML_ARRAY_TAG,
    XML_DICT_TAG,
    XML_ENCODING,
    XML_ENTRY_TAG,
    XML_INDENT,
    XML_NAME_ATTRIBUTE,
    XML_NUMBER_TAG,
    XML_ROOT_TAG,
    XML_STRING_TAG,
)


def build_xml(values):
    """Собрать XML-документ из списка верхнеуровневых значений."""
    root = ElementTree.Element(XML_ROOT_TAG)
    for value in values:
        append_value(root, value)
    ElementTree.indent(root, space=XML_INDENT)
    encoded = ElementTree.tostring(
        root,
        encoding=XML_ENCODING,
        xml_declaration=True,
    )
    return encoded.decode(XML_ENCODING)


def append_value(parent, value):
    """Добавить значение в виде вложенного элемента parent."""
    if isinstance(value, list):
        append_array(parent, value)
    elif isinstance(value, dict):
        append_dictionary(parent, value)
    elif isinstance(value, str):
        append_text(parent, XML_STRING_TAG, value)
    else:
        append_text(parent, XML_NUMBER_TAG, str(value))


def append_array(parent, items):
    """Добавить массив array с вложенными элементами."""
    element = ElementTree.SubElement(parent, XML_ARRAY_TAG)
    for item in items:
        append_value(element, item)


def append_dictionary(parent, entries):
    """Добавить словарь dict с элементами entry."""
    element = ElementTree.SubElement(parent, XML_DICT_TAG)
    for name, item in entries.items():
        entry = ElementTree.SubElement(element, XML_ENTRY_TAG)
        entry.set(XML_NAME_ATTRIBUTE, name)
        append_value(entry, item)


def append_text(parent, tag, text):
    """Добавить простой элемент с текстовым содержимым."""
    ElementTree.SubElement(parent, tag).text = text
