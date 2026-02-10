# search_id_only.py
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from backend.blockchain import DiplomaContract


def search_diploma():
    """Поиск диплома только по ID"""
    print("🔍 ПОИСК ДИПЛОМА ПО ID")
    print("=" * 40)

    try:
        # Инициализация контракта
        contract = DiplomaContract()
        print("✅ Подключено к блокчейну")

        while True:
            print("\n" + "-" * 40)
            print("Введите ID студента для поиска")
            print("Или 'q' для выхода")
            print("-" * 40)

            user_input = input("ID студента: ").strip()

            if user_input.lower() == 'q':
                print("👋 Выход...")
                break

            if not user_input:
                print("⚠️  Введите ID")
                continue

            try:
                student_id = int(user_input)
            except ValueError:
                print("❌ ID должен быть числом!")
                continue

            print(f"\n🔍 Ищем диплом #{student_id}...")

            # Проверяем диплом
            result = contract.verify_diploma(student_id)

            if result.get("exists"):
                print(f"\n✅ ДИПЛОМ НАЙДЕН!")
                print(f"   📋 ID студента: #{student_id}")

                # Получаем детали
                details = contract.get_diploma_details(student_id)
                if "error" not in details:
                    print(f"   📅 Дата выпуска: {details.get('date', 'Неизвестно')}")
                    print(f"   👤 Выпущен: {details.get('issued_by', 'Неизвестно')}")

                    ipfs_hash = details.get('ipfs_hash')
                    if ipfs_hash:
                        print(f"   🔗 IPFS хэш: {ipfs_hash}")
                        print(f"   🌐 Просмотр: https://ipfs.io/ipfs/{ipfs_hash}")
                else:
                    print(f"   ℹ️  Базовая информация доступна")
            else:
                print(f"\n❌ ДИПЛОМ НЕ НАЙДЕН")
                print(f"   ID #{student_id} отсутствует в системе")

            # Предлагаем продолжить поиск
            print("\n" + "-" * 40)

    except Exception as e:
        print(f"❌ Ошибка: {e}")
        print("Проверьте настройки в .env файле")


if __name__ == "__main__":
    search_diploma()