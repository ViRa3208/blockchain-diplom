# backend/web_api.py
from flask import Flask, jsonify, request, send_from_directory
from dotenv import load_dotenv
import os
import json
from web3 import Web3
import sys

# Добавляем текущую директорию в путь Python
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

app = Flask(__name__, static_folder='../frontend')
load_dotenv()


# Класс контракта прямо в этом файле
class DiplomaContract:
    def __init__(self):
        self.rpc_url = os.getenv("RPC_URL", "https://rpc.sepolia.org")
        self.contract_address = os.getenv("CONTRACT_ADDRESS")
        self.private_key = os.getenv("PRIVATE_KEY")
        self.owner_address = os.getenv("OWNER_ADDRESS")

        # Подключение
        self.web3 = Web3(Web3.HTTPProvider(self.rpc_url))
        if not self.web3.is_connected():
            raise ConnectionError(f"Не подключено к {self.rpc_url}")

        # Загрузка ABI
        abi_path = os.path.join(os.path.dirname(__file__), "..", "artifacts", "DiplomaRegistry.json")
        if not os.path.exists(abi_path):
            raise FileNotFoundError(f"ABI не найден: {abi_path}")

        with open(abi_path, "r") as f:
            contract_data = json.load(f)

        self.contract = self.web3.eth.contract(
            address=Web3.to_checksum_address(self.contract_address),
            abi=contract_data["abi"]
        )

        print(f"✅ Контракт загружен: {self.contract_address}")

    def verify_diploma(self, student_id):
        try:
            exists = self.contract.functions.verifyDiploma(student_id).call()
            return {"exists": exists, "student_id": student_id}
        except Exception as e:
            return {"exists": False, "error": str(e), "student_id": student_id}

    def get_diploma_details(self, student_id):
        try:
            ipfs_hash, timestamp, issued_by, exists = self.contract.functions.getDiploma(student_id).call()

            if not exists:
                return {"exists": False, "student_id": student_id}

            from datetime import datetime
            dt_object = datetime.fromtimestamp(timestamp) if timestamp > 0 else datetime.now()
            date_str = dt_object.strftime("%Y-%m-%d %H:%M:%S")

            return {
                "student_id": student_id,
                "ipfs_hash": ipfs_hash,
                "timestamp": timestamp,
                "date": date_str,
                "issued_by": issued_by,
                "exists": exists,
                "ipfs_url": f"https://ipfs.io/ipfs/{ipfs_hash}" if ipfs_hash else None
            }
        except Exception as e:
            return {"student_id": student_id, "error": str(e)}

    def register_diploma(self, student_id, ipfs_hash):
        try:
            # Проверяем существует ли
            exists = self.contract.functions.verifyDiploma(student_id).call()
            if exists:
                return {"success": False, "error": "Диплом уже существует"}

            # Подготовка транзакции
            nonce = self.web3.eth.get_transaction_count(self.owner_address)

            tx = self.contract.functions.registerDiploma(
                student_id,
                ipfs_hash
            ).build_transaction({
                'from': self.owner_address,
                'nonce': nonce,
                'gas': 300000,
                'gasPrice': self.web3.to_wei('2', 'gwei'),
                'chainId': self.web3.eth.chain_id
            })

            # Подпись
            signed_tx = self.web3.eth.account.sign_transaction(tx, self.private_key)

            # Отправка
            tx_hash = self.web3.eth.send_raw_transaction(signed_tx.rawTransaction)

            # Ожидание
            receipt = self.web3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)

            if receipt.status == 1:
                return {
                    "success": True,
                    "transaction_hash": tx_hash.hex(),
                    "block_number": receipt.blockNumber,
                    "gas_used": receipt.gasUsed,
                    "student_id": student_id
                }
            else:
                return {"success": False, "error": "Транзакция не прошла"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_contract_info(self):
        try:
            owner = self.contract.functions.owner().call()
            return {
                "address": self.contract_address,
                "owner": owner,
                "network": "Sepolia Testnet"
            }
        except:
            return {"error": "Не удалось получить информацию"}

    def check_balance(self):
        try:
            balance_wei = self.web3.eth.get_balance(self.owner_address)
            balance_eth = self.web3.from_wei(balance_wei, 'ether')
            return {
                "balance_eth": float(balance_eth),
                "has_funds": balance_wei > self.web3.to_wei('0.01', 'ether')
            }
        except:
            return None


# Глобальный объект контракта
contract = None


def init_contract():
    """Инициализация контракта"""
    global contract
    try:
        contract = DiplomaContract()
        return True
    except Exception as e:
        print(f"❌ Ошибка инициализации контракта: {e}")
        return False


@app.route('/')
def index():
    """Главная страница"""
    return send_from_directory('../frontend', 'index.html')


@app.route('/<path:path>')
def serve_static(path):
    """Статические файлы"""
    return send_from_directory('../frontend', path)


@app.route('/api/health', methods=['GET'])
def health_check():
    """Проверка здоровья системы"""
    try:
        if not contract:
            init_contract()

        info = contract.get_contract_info()
        balance = contract.check_balance()

        return jsonify({
            "status": "healthy",
            "contract_address": contract.contract_address,
            "contract_owner": contract.contract.functions.owner().call(),
            "owner_address": contract.owner_address,
            "balance_eth": balance['balance_eth'] if balance else 0,
            "network": "Sepolia Testnet",
            "block_number": contract.web3.eth.block_number,
            "gas_price_gwei": float(contract.web3.from_wei(contract.web3.eth.gas_price, 'gwei'))
        }), 200
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500


@app.route('/api/verify/<int:student_id>', methods=['GET'])
def verify_diploma(student_id):
    """Проверить диплом"""
    try:
        result = contract.verify_diploma(student_id)

        if result.get("exists"):
            details = contract.get_diploma_details(student_id)

            return jsonify({
                "exists": True,
                "valid": True,
                "student_id": student_id,
                "ipfs_hash": details.get('ipfs_hash'),
                "timestamp": details.get('timestamp'),
                "date": details.get('date'),
                "issued_by": details.get('issued_by'),
                "ipfs_url": details.get('ipfs_url'),
                "contract_address": contract.contract_address
            }), 200
        else:
            return jsonify({
                "exists": False,
                "student_id": student_id,
                "message": "Диплом не найден"
            }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/diploma/<int:student_id>', methods=['GET'])
def get_diploma(student_id):
    """Получить детали диплома"""
    try:
        details = contract.get_diploma_details(student_id)

        if details.get("exists"):
            return jsonify(details), 200
        else:
            return jsonify({
                "error": "Диплом не найден",
                "student_id": student_id
            }), 404

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/issue', methods=['POST'])
def issue_diploma():
    """Выпустить новый диплом"""
    try:
        data = request.json

        if not data:
            return jsonify({"error": "Нет данных"}), 400

        if 'student_id' not in data or 'ipfs_hash' not in data:
            return jsonify({"error": "Отсутствуют обязательные поля"}), 400

        student_id = int(data['student_id'])
        ipfs_hash = data['ipfs_hash']

        # Проверяем, не существует ли уже
        exists = contract.verify_diploma(student_id).get("exists")
        if exists:
            return jsonify({
                "error": f"Диплом для студента #{student_id} уже существует"
            }), 400

        # Регистрируем диплом
        result = contract.register_diploma(student_id, ipfs_hash)

        if result['success']:
            return jsonify({
                "success": True,
                "message": "Диплом успешно выпущен",
                "student_id": student_id,
                "transaction_hash": result['transaction_hash'],
                "block_number": result['block_number'],
                "gas_used": result.get('gas_used'),
                "etherscan_url": f"https://sepolia.etherscan.io/tx/{result['transaction_hash']}",
                "contract_address": contract.contract_address
            }), 200
        else:
            return jsonify({
                "error": result.get('error', 'Unknown error'),
                "transaction_hash": result.get('transaction_hash')
            }), 500

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/batch_verify', methods=['POST'])
def batch_verify():
    """Массовая проверка дипломов"""
    try:
        data = request.json
        student_ids = data.get('student_ids', []) if data else []

        if not student_ids:
            return jsonify({"error": "Нет ID для проверки"}), 400

        results = []

        for student_id_str in student_ids:
            try:
                student_id = int(student_id_str)
                result = contract.verify_diploma(student_id)
                results.append({"student_id": student_id, **result})
            except Exception as e:
                results.append({"student_id": student_id_str, "error": str(e)})

        return jsonify({
            "total": len(results),
            "results": results
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/test', methods=['GET'])
def test():
    """Тестовый эндпоинт"""
    return jsonify({
        "message": "Diploma Registry API работает!",
        "endpoints": {
            "GET /api/health": "Статус системы",
            "POST /api/issue": "Выпуск диплома",
            "GET /api/verify/<id>": "Проверка диплома",
            "GET /api/diploma/<id>": "Детали диплома",
            "POST /api/batch_verify": "Массовая проверка"
        }
    })


if __name__ == '__main__':
    print("🎓 Запуск веб-интерфейса Diploma Registry...")
    print("=" * 50)

    # Создаем папку для фронтенда
    os.makedirs('../frontend', exist_ok=True)

    # Инициализируем контракт
    if init_contract():
        print("✅ Контракт инициализирован")
        print("🌐 Веб-интерфейс доступен по: http://localhost:8080")
        print("📡 API доступен по: http://localhost:8080/api/health")
        print("=" * 50)
        app.run(host='0.0.0.0', port=8080, debug=True)
    else:
        print("❌ Не удалось инициализировать контракт")
        print("   Проверьте настройки в .env файле")