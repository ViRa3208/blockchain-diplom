# register_diploma.py - ВЕРСИЯ С ИНТЕРАКТИВНЫМ ВВОДОМ
import requests
import json
import sys


def check_api_available():
    """Проверить доступность API"""
    try:
        response = requests.get("http://localhost:5000/api/health", timeout=5)
        if response.status_code == 200:
            print("✅ Сервер API доступен")
            return True
        else:
            print(f"⚠️  Сервер ответил кодом {response.status_code}")
            return False
    except:
        print("❌ Сервер API не доступен!")
        print("   Запустите сервер в отдельном окне:")
        print("   python backend/app_final_working.py")
        return False


def get_user_input():
    """Получить данные от пользователя"""
    print("\n📝 Введите данные для регистрации диплома")
    print("-" * 40)

    # Ввод ID студента
    while True:
        try:
            student_id = input("ID студента (число): ").strip()
            if not student_id:
                print("⚠️  ID студента обязателен")
                continue

            student_id = int(student_id)
            if student_id <= 0:
                print("⚠️  ID должен быть положительным числом")
                continue

            break
        except ValueError:
            print("❌ ID должен быть числом")

    # Ввод IPFS хэша
    while True:
        ipfs_hash = input("IPFS хэш документа: ").strip()
        if not ipfs_hash:
            print("⚠️  IPFS хэш обязателен")
            continue

        # Базовая проверка формата IPFS хэша
        if len(ipfs_hash) < 10:
            print("⚠️  IPFS хэш слишком короткий")
            continue

        break

    # Дополнительные данные (опционально)
    print("\n📄 Дополнительная информация (можно пропустить):")
    student_name = input("Имя студента: ").strip() or "Не указано"
    university = input("Университет: ").strip() or "Не указан"
    degree = input("Специальность/Степень: ").strip() or "Не указано"
    year = input("Год выпуска: ").strip() or "Не указан"

    return {
        "student_id": student_id,
        "ipfs_hash": ipfs_hash,
        "student_name": student_name,
        "university": university,
        "degree": degree,
        "year": year
    }


def confirm_registration(data):
    """Подтверждение данных перед отправкой"""
    print("\n📋 ПОДТВЕРЖДЕНИЕ ДАННЫХ")
    print("=" * 40)
    print(f"👤 ID студента: #{data['student_id']}")
    print(f"📛 Имя: {data['student_name']}")
    print(f"🏛️  Университет: {data['university']}")
    print(f"🎓 Степень: {data['degree']}")
    print(f"📅 Год выпуска: {data['year']}")
    print(f"🔗 IPFS хэш: {data['ipfs_hash']}")
    print("=" * 40)

    while True:
        confirm = input("\n✅ Все верно? (y/n): ").strip().lower()
        if confirm in ['y', 'yes', 'да', 'д']:
            return True
        elif confirm in ['n', 'no', 'нет', 'н']:
            return False
        else:
            print("⚠️  Пожалуйста, введите 'y' или 'n'")


def register_diploma_api(student_id, ipfs_hash):
    """Зарегистрировать диплом через API"""
    url = "http://localhost:5000/api/issue"
    data = {
        "student_id": student_id,
        "ipfs_hash": ipfs_hash
    }

    try:
        print(f"\n📤 Отправка запроса на регистрацию...")
        print(f"   Студент ID: {student_id}")
        print(f"   IPFS хэш: {ipfs_hash}")

        response = requests.post(url, json=data, timeout=30)
        result = response.json()

        print(f"📥 Ответ от сервера (код {response.status_code}):")

        if response.status_code == 200 and result.get("success"):
            print(f"\n✅ Диплом успешно зарегистрирован!")
            print(f"   Студент ID: #{student_id}")
            print(f"   Транзакция: {result.get('transaction_hash')}")
            print(f"   Блок: #{result.get('block_number')}")
            print(f"   Gas использовано: {result.get('gas_used')}")
            print(f"   Etherscan: {result.get('etherscan_url')}")
            return True, result
        else:
            print(f"\n❌ Ошибка при регистрации:")
            print(f"   Сообщение: {result.get('error', 'Unknown error')}")
            return False, result

    except requests.exceptions.ConnectionError:
        print(f"❌ Не удалось подключиться к серверу!")
        return False, None
    except requests.exceptions.Timeout:
        print(f"❌ Таймаут подключения")
        return False, None
    except Exception as e:
        print(f"❌ Неожиданная ошибка: {type(e).__name__}: {e}")
        return False, None


def check_registered_diploma(student_id):
    """Проверить зарегистрированный диплом"""
    try:
        print(f"\n🔍 Проверка регистрации диплома #{student_id}...")
        response = requests.get(f"http://localhost:5000/api/verify/{student_id}", timeout=10)

        if response.status_code == 200:
            result = response.json()
            if result.get("exists"):
                print(f"✅ Диплом подтвержден в системе!")
                print(f"   Статус: ВАЛИДНЫЙ")
                print(f"   Дата: {result.get('date', 'Неизвестно')}")
                return True
            else:
                print(f"⚠️  Диплом не найден в системе")
                return False
        else:
            print(f"⚠️  Ошибка при проверке: {response.status_code}")
            return False

    except Exception as e:
        print(f"⚠️  Не удалось проверить диплом: {e}")
        return False


def main_menu():
    """Главное меню программы"""
    while True:
        print("\n" + "=" * 50)
        print("🎓 СИСТЕМА РЕГИСТРАЦИИ ДИПЛОМОВ")
        print("=" * 50)
        print("1. 📝 Зарегистрировать новый диплом")
        print("2. 🔍 Проверить существующий диплом")
        print("3. 📊 Статус системы")
        print("4. 🚪 Выход")
        print("=" * 50)

        choice = input("Выберите действие (1-4): ").strip()

        if choice == "1":
            register_new_diploma()
        elif choice == "2":
            check_existing_diploma()
        elif choice == "3":
            check_system_status()
        elif choice == "4":
            print("\n👋 Выход из программы...")
            break
        else:
            print("❌ Неверный выбор. Пожалуйста, выберите 1-4")


def register_new_diploma():
    """Зарегистрировать новый диплом"""
    print("\n📝 РЕГИСТРАЦИЯ НОВОГО ДИПЛОМА")
    print("-" * 40)

    # Получаем данные от пользователя
    data = get_user_input()

    # Подтверждаем
    if not confirm_registration(data):
        print("❌ Регистрация отменена пользователем")
        return

    # Регистрируем через API
    success, result = register_diploma_api(data["student_id"], data["ipfs_hash"])

    if success:
        # Проверяем регистрацию
        check_registered_diploma(data["student_id"])

        print("\n" + "=" * 50)
        print("✅ РЕГИСТРАЦИЯ УСПЕШНО ЗАВЕРШЕНА")
        print("=" * 50)
        print(f"Для проверки диплома в браузере:")
        print(f"  http://localhost:5000/api/verify/{data['student_id']}")
        print("=" * 50)

        # Предлагаем зарегистрировать еще один
        while True:
            another = input("\n📝 Зарегистрировать еще один диплом? (y/n): ").strip().lower()
            if another in ['y', 'yes', 'да', 'д']:
                register_new_diploma()
                return
            elif another in ['n', 'no', 'нет', 'н']:
                return
            else:
                print("⚠️  Пожалуйста, введите 'y' или 'n'")


def check_existing_diploma():
    """Проверить существующий диплом"""
    print("\n🔍 ПРОВЕРКА СУЩЕСТВУЮЩЕГО ДИПЛОМА")
    print("-" * 40)

    while True:
        try:
            student_id = input("Введите ID студента для проверки: ").strip()
            if not student_id:
                print("⚠️  Введите ID")
                continue

            student_id = int(student_id)
            break
        except ValueError:
            print("❌ ID должен быть числом")

    # Проверяем диплом
    try:
        print(f"\n🔍 Проверка диплома #{student_id}...")
        response = requests.get(f"http://localhost:5000/api/verify/{student_id}", timeout=10)

        if response.status_code == 200:
            result = response.json()

            if result.get("exists"):
                print(f"\n✅ ДИПЛОМ НАЙДЕН")
                print("=" * 30)
                print(f"👤 ID студента: #{result['student_id']}")
                print(f"📅 Дата выпуска: {result.get('date', 'Неизвестно')}")
                print(f"👤 Выпущен: {result.get('issued_by', 'Неизвестно')}")

                if result.get('ipfs_hash'):
                    print(f"🔗 IPFS хэш: {result['ipfs_hash']}")
                    print(f"🌐 Ссылка: {result.get('ipfs_url', 'Недоступно')}")

                print(f"📋 Статус: {'ВАЛИДНЫЙ' if result.get('valid') else 'НЕИЗВЕСТНО'}")
                print("=" * 30)
            else:
                print(f"\n❌ ДИПЛОМ НЕ НАЙДЕН")
                print(f"Диплом с ID #{student_id} отсутствует в системе.")
        else:
            print(f"❌ Ошибка при проверке: {response.status_code}")

    except Exception as e:
        print(f"❌ Ошибка: {e}")


def check_system_status():
    """Проверить статус системы"""
    print("\n📊 СТАТУС СИСТЕМЫ")
    print("-" * 40)

    try:
        response = requests.get("http://localhost:5000/api/health", timeout=5)

        if response.status_code == 200:
            data = response.json()

            print(f"✅ Система работает")
            print(f"📍 Контракт: {data.get('contract_address', 'Неизвестно')}")
            print(f"👤 Владелец контракта: {data.get('contract_owner', 'Неизвестно')}")
            print(f"💰 Баланс: {data.get('balance_eth', 0):.4f} ETH")
            print(f"🌐 Сеть: {data.get('network', 'Неизвестно')}")
            print(f"📦 Блок: #{data.get('block_number', 0)}")
            print(f"⛽ Gas цена: {data.get('gas_price_gwei', 0):.1f} Gwei")
        else:
            print(f"⚠️  Сервер ответил кодом {response.status_code}")

    except Exception as e:
        print(f"❌ Не удалось получить статус: {e}")


def quick_register():
    """Быстрая регистрация (для вызова с аргументами)"""
    if len(sys.argv) >= 3:
        student_id = int(sys.argv[1])
        ipfs_hash = sys.argv[2]

        print("🎓 Быстрая регистрация диплома")
        print("=" * 40)

        if check_api_available():
            success, result = register_diploma_api(student_id, ipfs_hash)
            if success:
                sys.exit(0)
            else:
                sys.exit(1)
    else:
        print("❌ Использование для быстрой регистрации:")
        print("    python register_diploma.py <ID_студента> <IPFS_хэш>")
        print("\nПример:")
        print("    python register_diploma.py 1001 QmXoypizjW3WknFiJnKLwHCnL72vedxjQkDDP1mXWo6uco")


# Главная функция
if __name__ == "__main__":
    print("🎓 СИСТЕМА РЕГИСТРАЦИИ ДИПЛОМОВ")
    print("=" * 50)

    # Проверяем доступность API
    if not check_api_available():
        sys.exit(1)

    # Если переданы аргументы - быстрая регистрация
    if len(sys.argv) >= 3:
        quick_register()
    else:
        # Иначе - интерактивный режим
        main_menu()

    print("\n" + "=" * 50)
    print("✅ Программа завершена")
    print("=" * 50)