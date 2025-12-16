from datetime import datetime, date
import re
from typing import Optional, Dict, Any, Callable, List, Union

# ============== Парсеры ==============

class BaseParser:
    """Базовый класс парсера"""
    def parse(self, value: str) -> Any:
        """Парсит строковое значение в соответствующий тип"""
        raise NotImplementedError


class TextParser(BaseParser):
    """Парсер текстовых полей"""
    def parse(self, value: str) -> Optional[str]:
        """Возвращает строку или None если пусто"""
        if not value.strip():
            return None
        return value.strip()


class IntParser(BaseParser):
    """Парсер целых чисел"""
    def parse(self, value: str) -> Optional[int]:
        """Парсит целое число, допускает пробелы по краям"""
        value = value.strip()
        if not value:
            return None
        
        try:
            # Убираем возможные пробелы внутри числа (например, "1 000")
            value = value.replace(" ", "")
            return int(value)
        except ValueError:
            raise ValueError(f"Некорректное целое число: {value}")


class DateParser(BaseParser):
    """Парсер дат в формате день.месяц.год"""
    def parse(self, value: str) -> Optional[date]:
        """Парсит дату в формате DD.MM.YYYY"""
        value = value.strip()
        if not value:
            return None
        
        try:
            day, month, year = map(int, value.split('.'))
            return date(year, month, day)
        except (ValueError, AttributeError):
            raise ValueError(f"Некорректная дата: {value}. Ожидается формат ДД.ММ.ГГГГ")


# ============== Валидаторы ==============

class BaseValidator:
    """Базовый класс валидатора"""
    def validate(self, value: Any) -> bool:
        """Проверяет значение на соответствие правилу"""
        raise NotImplementedError
    
    def __call__(self, value: Any) -> bool:
        """Позволяет использовать валидатор как функцию"""
        return self.validate(value)


class RequiredValidator(BaseValidator):
    """Проверяет, что поле не пустое"""
    def validate(self, value: Any) -> bool:
        return value is not None and str(value).strip() != ""


class NotEmptyValidator(BaseValidator):
    """Проверяет, что строка содержит хотя бы один не-пробельный символ"""
    def validate(self, value: str) -> bool:
        if value is None:
            return False
        return bool(str(value).strip())


class MinLengthValidator(BaseValidator):
    """Проверяет минимальную длину строки"""
    def __init__(self, min_length: int):
        self.min_length = min_length
    
    def validate(self, value: str) -> bool:
        if value is None:
            return True  # Не обязательное поле
        return len(str(value)) >= self.min_length


class MaxLengthValidator(BaseValidator):
    """Проверяет максимальную длину строки"""
    def __init__(self, max_length: int):
        self.max_length = max_length
    
    def validate(self, value: str) -> bool:
        if value is None:
            return True  # Не обязательное поле
        return len(str(value)) <= self.max_length


class MinValueValidator(BaseValidator):
    """Проверяет минимальное значение числа"""
    def __init__(self, min_value: int):
        self.min_value = min_value
    
    def validate(self, value: int) -> bool:
        if value is None:
            return True  # Не обязательное поле
        return value >= self.min_value


class MaxValueValidator(BaseValidator):
    """Проверяет максимальное значение числа"""
    def __init__(self, max_value: int):
        self.max_value = max_value
    
    def validate(self, value: int) -> bool:
        if value is None:
            return True  # Не обязательное поле
        return value <= self.max_value


class AfterDateValidator(BaseValidator):
    """Проверяет, что дата после указанной даты"""
    def __init__(self, after_date: Union[date, str]):
        if isinstance(after_date, str):
            after_date = DateParser().parse(after_date)
        self.after_date = after_date
    
    def validate(self, value: date) -> bool:
        if value is None:
            return True  # Не обязательное поле
        return value > self.after_date


class BeforeDateValidator(BaseValidator):
    """Проверяет, что дата до указанной даты"""
    def __init__(self, before_date: Union[date, str]):
        if isinstance(before_date, str):
            before_date = DateParser().parse(before_date)
        self.before_date = before_date
    
    def validate(self, value: date) -> bool:
        if value is None:
            return True  # Не обязательное поле
        return value < self.before_date


class InPastValidator(BaseValidator):
    """Проверяет, что дата в прошлом"""
    def validate(self, value: date) -> bool:
        if value is None:
            return True  # Не обязательное поле
        return value < date.today()


class InFutureValidator(BaseValidator):
    """Проверяет, что дата в будущем"""
    def validate(self, value: date) -> bool:
        if value is None:
            return True  # Не обязательное поле
        return value > date.today()


class PhoneValidator(BaseValidator):
    """Проверяет формат телефона +7xxxxxxxxxx"""
    def validate(self, value: str) -> bool:
        if value is None:
            return True  # Не обязательное поле
        
        # Проверяем формат +7 и затем 10 цифр
        pattern = r'^\+7\d{10}$'
        return bool(re.match(pattern, str(value)))


class EmailValidator(BaseValidator):
    """Проверяет формат email"""
    def validate(self, value: str) -> bool:
        if value is None:
            return True  # Не обязательное поле
        
        # Базовый паттерн для проверки email
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, str(value)))


class ComposeValidator(BaseValidator):
    """Объединяет несколько валидаторов"""
    def __init__(self, *validators: BaseValidator):
        self.validators = validators
    
    def validate(self, value: Any) -> bool:
        for validator in self.validators:
            if not validator.validate(value):
                return False
        return True


# ============== Валидатор поля ==============

class FieldValidator(BaseValidator):
    """Валидатор одного поля с парсером и проверками"""
    def __init__(self, parser: BaseParser, validator: BaseValidator):
        self.parser = parser
        self.validator = validator
    
    def validate(self, value: str) -> bool:
        try:
            # Парсим значение
            parsed_value = self.parser.parse(value)
            # Проверяем с помощью валидатора
            return self.validator.validate(parsed_value)
        except (ValueError, TypeError):
            # Если парсинг не удался, значение неверное
            return False


# ============== Валидатор формы ==============

class FormValidator(BaseValidator):
    """Валидатор всей формы с несколькими полями"""
    def __init__(self, fields: Dict[str, FieldValidator]):
        self.fields = fields
    
    def validate(self, form_data: Dict[str, str]) -> Dict[str, bool]:
        """Проверяет все поля формы, возвращает словарь с результатами"""
        results = {}
        for field_name, validator in self.fields.items():
            value = form_data.get(field_name, "")
            results[field_name] = validator.validate(value)
        return results
    
    def validate_all(self, form_data: Dict[str, str]) -> bool:
        """Проверяет, все ли поля формы валидны"""
        results = self.validate(form_data)
        return all(results.values())


# ============== Пример использования ==============

if __name__ == "__main__":
    print("=== Пример 1: Валидация одного поля ===")
    
    # Валидатор телефона
    phone_validator = FieldValidator(
        TextParser(),
        ComposeValidator(RequiredValidator(), PhoneValidator())
    )
    
    # Валидатор оценки
    score_validator = FieldValidator(
        IntParser(),
        ComposeValidator(RequiredValidator(), MinValueValidator(60))
    )
    
    # Валидатор даты рождения
    birthdate_validator = FieldValidator(
        DateParser(),InPastValidator()
    )
    
    print("Телефон +78005553535:", phone_validator("+78005553535"))
    print("Телефон abrada:", phone_validator("abrada"))
    print("Оценка -10:", score_validator("-10"))
    print("Оценка 75:", score_validator("75"))
    print("Дата рождения 19.05.2001:", birthdate_validator("19.05.2001"))
    print("Дата рождения 19.05.2025 (будущее):", birthdate_validator("19.05.2025"))
    
    print("\n=== Пример 2: Валидация формы ===")
    
    # Создаем валидаторы для полей формы
    form_fields = {
        "name": FieldValidator(
            TextParser(),
            ComposeValidator(NotEmptyValidator(), MaxLengthValidator(100))
        ),
        "password": FieldValidator(
            TextParser(),
            ComposeValidator(RequiredValidator(), MinLengthValidator(8), MaxLengthValidator(40))
        ),
        "phone": FieldValidator(
            TextParser(),
            PhoneValidator()  # Не обязательное поле
        ),
        "email": FieldValidator(
            TextParser(),
            ComposeValidator(RequiredValidator(), EmailValidator())
        ),
        "age": FieldValidator(
            IntParser(),
            ComposeValidator(RequiredValidator(), MinValueValidator(18), MaxValueValidator(100))
        ),
        "birthdate": FieldValidator(
            DateParser(),
            ComposeValidator(RequiredValidator(), InPastValidator())
        )
    }
    
    form_validator = FormValidator(form_fields)
    
    # Тестовые данные
    test_data = {
        "name": "Иванов Иван Иванович",
        "password": "qwerty12",
        "phone": "+79123456789",
        "email": "ivanov@example.com",
        "age": "25",
        "birthdate": "15.05.1998"
    }
    
    results = form_validator.validate(test_data)
    print("Результаты валидации:")
    for field, is_valid in results.items():
        print(f"  {field}: {'✓' if is_valid else '✗'}")
    
    print(f"\nВся форма валидна: {form_validator.validate_all(test_data)}")
    
    # Тест с неверными данными
    print("\n=== Пример 3: Форма с ошибками ===")
    bad_data = {
        "name": "   ",  # Только пробелы
        "password": "123",  # Слишком короткий
        "phone": "89123456789",  # Неправильный формат
        "email": "not-an-email",
        "age": "16",  # Меньше 18
        "birthdate": "15.05.2025"  # В будущем
    }
    
    bad_results = form_validator.validate(bad_data)
    print("Результаты валидации (с ошибками):")
    for field, is_valid in bad_results.items():
        print(f"  {field}: {'✓' if is_valid else '✗'}")
    
    print(f"\nВся форма валидна: {form_validator.validate_all(bad_data)}")