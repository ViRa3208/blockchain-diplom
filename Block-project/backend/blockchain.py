import os
import json
from web3 import Web3
from dotenv import load_dotenv

load_dotenv()


class DiplomaContract:
    """
    Класс для взаимодействия со смарт-контрактом DiplomaRegistry
    """

    def __init__(self, rpc_url=None, contract_address=None):
        # Настройки из .env или параметров
        self.rpc_url = rpc_url or os.getenv("RPC_URL")
        self.contract_address = contract_address or os.getenv("CONTRACT_ADDRESS")
        self.private_key = os.getenv("PRIVATE_KEY")
        self.owner_address = os.getenv("OWNER_ADDRESS")

        # Проверка наличия всех переменных
        required_vars = {
            "RPC_URL": self.rpc_url,
            "CONTRACT_ADDRESS": self.contract_address,
            "PRIVATE_KEY": self.private_key,
            "OWNER_ADDRESS": self.owner_address
        }

        missing_vars = [name for name, value in required_vars.items() if not value]
        if missing_vars:
            raise ValueError(f"Отсутствуют переменные окружения: {', '.join(missing_vars)}")

        # Подключение к блокчейну
        self.web3 = Web3(Web3.HTTPProvider(self.rpc_url))

        if not self.web3.is_connected():
            raise ConnectionError(f"Не удалось подключиться к блокчейну: {self.rpc_url}")

        # Загрузка контракта
        self.contract = self._load_contract()

        print(f"✅ Успешно подключено к {self.rpc_url}")
        print(f"✅ Контракт: {self.contract_address}")
        print(f"✅ Цепочка ID: {self.web3.eth.chain_id}")

    def _load_contract(self):
        """Загрузить ABI контракта и создать объект"""
        try:
            # Путь к файлу ABI
            abi_path = os.path.join(os.path.dirname(__file__), "..", "artifacts", "DiplomaRegistry.json")

            if not os.path.exists(abi_path):
                raise FileNotFoundError(f"Файл ABI не найден: {abi_path}")

            with open(abi_path, "r") as f:
                contract_data = json.load(f)

            # Создаем объект контракта
            contract = self.web3.eth.contract(
                address=Web3.to_checksum_address(self.contract_address),
                abi=contract_data["abi"]
            )

            return contract

        except Exception as e:
            raise Exception(f"Ошибка загрузки контракта: {str(e)}")

    def get_contract_info(self):
        """Получить информацию о контракте"""
        try:
            owner = self.contract.functions.owner().call()
            code_size = len(self.web3.eth.get_code(self.contract_address))

            return {
                "address": self.contract_address,
                "owner": owner,
                "owner_is_me": owner.lower() == self.owner_address.lower(),
                "code_size_bytes": code_size,
                "chain_id": self.web3.eth.chain_id,
                "network": "Sepolia Testnet" if self.web3.eth.chain_id == 11155111 else "Unknown",
                "balance": f"{self.web3.from_wei(self.web3.eth.get_balance(self.owner_address), 'ether')} ETH"
            }
        except Exception as e:
            return {"error": str(e)}

    def register_diploma(self, student_id, ipfs_hash, student_name=None, university=None):
        """
        Зарегистрировать диплом в блокчейне

        Args:
            student_id: ID студента (число)
            ipfs_hash: Хэш IPFS документа
            student_name: Имя студента (опционально, не хранится в блокчейне)
            university: Университет (опционально, не хранится в блокчейне)

        Returns:
            dict: Результат транзакции
        """
        try:
            # Проверяем, существует ли уже диплом
            exists = self.contract.functions.verifyDiploma(student_id).call()
            if exists:
                return {
                    "success": False,
                    "error": f"Диплом для студента #{student_id} уже существует"
                }

            # Подготавливаем транзакцию
            nonce = self.web3.eth.get_transaction_count(self.owner_address)

            transaction = self.contract.functions.registerDiploma(
                student_id,
                ipfs_hash
            ).build_transaction({
                'from': self.owner_address,
                'nonce': nonce,
                'gas': 300000,
                'gasPrice': self.web3.to_wei('2', 'gwei'),
                'chainId': self.web3.eth.chain_id
            })

            # Подписываем транзакцию
            signed_txn = self.web3.eth.account.sign_transaction(
                transaction,
                private_key=self.private_key
            )

            # Отправляем транзакцию
            tx_hash = self.web3.eth.send_raw_transaction(signed_txn.rawTransaction)

            # Ждем подтверждения
            receipt = self.web3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)

            if receipt.status == 1:
                # Получаем информацию о событии
                events = self.contract.events.DiplomaRegistered().process_receipt(receipt)

                return {
                    "success": True,
                    "transaction_hash": tx_hash.hex(),
                    "block_number": receipt.blockNumber,
                    "gas_used": receipt.gasUsed,
                    "student_id": student_id,
                    "event_data": {
                        "ipfs_hash": events[0].args.ipfsHash if events else ipfs_hash,
                        "timestamp": events[0].args.timestamp if events else receipt.blockNumber,
                        "issued_by": events[0].args.issuedBy if events else self.owner_address
                    } if events else None,
                    "message": f"Диплом успешно зарегистрирован для студента #{student_id}"
                }
            else:
                return {
                    "success": False,
                    "error": "Транзакция не прошла",
                    "transaction_hash": tx_hash.hex()
                }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def verify_diploma(self, student_id):
        """
        Проверить существование диплома

        Args:
            student_id: ID студента

        Returns:
            dict: Результат проверки
        """
        try:
            exists = self.contract.functions.verifyDiploma(student_id).call()

            result = {
                "student_id": student_id,
                "exists": exists,
                "status": "VALID" if exists else "NOT_FOUND"
            }

            # Если диплом существует, получаем дополнительную информацию
            if exists:
                details = self.get_diploma_details(student_id)
                if "error" not in details:
                    result.update(details)

            return result

        except Exception as e:
            return {"student_id": student_id, "exists": False, "error": str(e)}

    def get_diploma_details(self, student_id):
        """
        Получить детальную информацию о дипломе

        Args:
            student_id: ID студента

        Returns:
            dict: Информация о дипломе
        """
        try:
            # Вызываем функцию контракта
            ipfs_hash, timestamp, issued_by, exists = self.contract.functions.getDiploma(student_id).call()

            if not exists:
                return {
                    "student_id": student_id,
                    "exists": False,
                    "error": "Диплом не найден"
                }

            # Конвертируем timestamp
            from datetime import datetime
            try:
                dt_object = datetime.fromtimestamp(timestamp)
                date_str = dt_object.strftime("%Y-%m-%d %H:%M:%S")
            except:
                date_str = str(timestamp)

            return {
                "student_id": student_id,
                "ipfs_hash": ipfs_hash,
                "timestamp": timestamp,
                "date": date_str,
                "issued_by": issued_by,
                "exists": exists,
                "ipfs_url": f"https://ipfs.io/ipfs/{ipfs_hash}" if ipfs_hash else None,
                "block_explorer_url": f"https://sepolia.etherscan.io/address/{self.contract_address}#readContract"
            }

        except Exception as e:
            return {"student_id": student_id, "error": str(e)}

    def get_owner(self):
        """Получить адрес владельца контракта"""
        try:
            return self.contract.functions.owner().call()
        except:
            return None

    def check_balance(self):
        """Проверить баланс кошелька"""
        try:
            balance_wei = self.web3.eth.get_balance(self.owner_address)
            balance_eth = self.web3.from_wei(balance_wei, 'ether')
            return {
                "address": self.owner_address,
                "balance_wei": balance_wei,
                "balance_eth": float(balance_eth),
                "has_funds": balance_wei > self.web3.to_wei('0.01', 'ether')
            }
        except:
            return None


# Пример использования
if __name__ == "__main__":
    # Тестирование класса
    try:
        # Инициализация
        contract = DiplomaContract()

        # Информация о контракте
        print("\n📋 Информация о контракте:")
        info = contract.get_contract_info()
        for key, value in info.items():
            print(f"  {key}: {value}")

        # Проверка баланса
        print("\n💰 Баланс кошелька:")
        balance = contract.check_balance()
        if balance:
            print(f"  Адрес: {balance['address']}")
            print(f"  Баланс: {balance['balance_eth']} ETH")
            print(f"  Достаточно средств: {'✅' if balance['has_funds'] else '❌'}")

        # Тестовая проверка диплома
        print("\n🔍 Тестовая проверка диплома:")
        test_id = 12345
        verification = contract.verify_diploma(test_id)
        print(f"  Студент #{test_id}: {verification['status']}")

        print("\n✅ Blockchain module is ready!")

    except Exception as e:
        print(f"❌ Ошибка: {e}")