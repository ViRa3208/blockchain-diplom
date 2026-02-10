// frontend/app.js
class DiplomaApp {
    constructor() {
        this.API_URL = 'http://localhost:5000/api';
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.checkSystemHealth();
        this.loadRecentActions();
    }

    setupEventListeners() {
        // Переключение вкладок
        document.querySelectorAll('.tab').forEach(tab => {
            tab.addEventListener('click', (e) => this.switchTab(e));
        });

        // Отправка формы выпуска диплома
        document.getElementById('issueForm').addEventListener('submit', (e) => this.issueDiploma(e));

        // Поиск по Enter
        ['studentId', 'ipfsHash', 'verifyStudentId', 'searchId'].forEach(id => {
            const element = document.getElementById(id);
            if (element) {
                element.addEventListener('keypress', (e) => {
                    if (e.key === 'Enter') {
                        e.preventDefault();
                        if (id === 'studentId' || id === 'ipfsHash') {
                            document.getElementById('issueForm').dispatchEvent(new Event('submit'));
                        } else if (id === 'verifyStudentId') {
                            this.verifyDiploma();
                        } else if (id === 'searchId') {
                            this.searchDiploma();
                        }
                    }
                });
            }
        });
    }

    switchTab(event) {
        const tabName = event.target.dataset.tab;

        // Обновляем активные вкладки
        document.querySelectorAll('.tab').forEach(tab => tab.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));

        event.target.classList.add('active');
        document.getElementById(`${tabName}-tab`).classList.add('active');

        // Если выбрана вкладка системы - обновляем статус
        if (tabName === 'system') {
            this.refreshSystemStatus();
        }
    }

    async checkSystemHealth() {
        const indicator = document.getElementById('statusIndicator');
        const statusText = document.getElementById('statusText');

        try {
            const response = await fetch(`${this.API_URL}/health`);
            const data = await response.json();

            if (response.status === 200) {
                indicator.classList.remove('offline');
                statusText.textContent = `Подключено к ${data.network || 'блокчейну'}`;
                document.getElementById('blockInfo').textContent = `Блок: #${data.block_number}`;
            } else {
                throw new Error('API error');
            }
        } catch (error) {
            indicator.classList.add('offline');
            statusText.textContent = 'API не доступен';
        }
    }

    async issueDiploma(event) {
        event.preventDefault();

        const btn = document.getElementById('issueBtn');
        const originalText = btn.innerHTML;
        const resultDiv = document.getElementById('issueResult');

        // Получаем данные
        const studentId = document.getElementById('studentId').value;
        const ipfsHash = document.getElementById('ipfsHash').value;

        if (!studentId || !ipfsHash) {
            this.showResult(resultDiv, 'error', '⚠️ Заполните все поля');
            return;
        }

        const formData = {
            student_id: parseInt(studentId),
            ipfs_hash: ipfsHash
        };

        // Показываем загрузку
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Отправка...';
        btn.disabled = true;

        try {
            const response = await fetch(`${this.API_URL}/issue`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(formData)
            });

            const result = await response.json();

            if (response.status === 200 && result.success) {
                // Очищаем форму
                document.getElementById('issueForm').reset();

                this.showResult(resultDiv, 'success',
                    `✅ Диплом успешно выпущен!<br><br>
                    <strong>ID студента:</strong> #${formData.student_id}<br>
                    <strong>Транзакция:</strong> ${result.transaction_hash}<br>
                    <strong>Блок:</strong> #${result.block_number}<br><br>
                    <a href="${result.etherscan_url}" target="_blank" class="btn btn-primary">
                        <i class="fas fa-external-link-alt"></i> Посмотреть в Etherscan
                    </a>`);

                this.saveRecentAction('Выпуск', `Диплом #${formData.student_id} выпущен`, result.transaction_hash);
            } else {
                this.showResult(resultDiv, 'error',
                    `❌ Ошибка: ${result.error || 'Неизвестная ошибка'}`);
            }
        } catch (error) {
            this.showResult(resultDiv, 'error',
                `❌ Ошибка подключения к API<br><br>
                Убедитесь, что сервер запущен на порту 5000`);
        } finally {
            btn.innerHTML = originalText;
            btn.disabled = false;
        }
    }

    async verifyDiploma() {
        const studentId = document.getElementById('verifyStudentId').value;
        const resultDiv = document.getElementById('verifyResult');

        if (!studentId) {
            this.showResult(resultDiv, 'error', '⚠️ Введите ID студента');
            return;
        }

        this.showResult(resultDiv, 'info', '<i class="fas fa-spinner fa-spin"></i> Проверка...');

        try {
            const response = await fetch(`${this.API_URL}/verify/${studentId}`);
            const data = await response.json();

            if (data.exists) {
                this.showResult(resultDiv, 'success',
                    `✅ Диплом найден!<br><br>
                    <strong>ID студента:</strong> #${data.student_id}<br>
                    <strong>Дата выпуска:</strong> ${data.date}<br>
                    <strong>Выпущен:</strong> ${data.issued_by}<br>
                    <strong>IPFS хэш:</strong> ${data.ipfs_hash || 'Не указан'}<br><br>
                    ${data.ipfs_url ?
                        `<a href="${data.ipfs_url}" target="_blank" class="btn btn-primary">
                            <i class="fas fa-external-link-alt"></i> Просмотреть в IPFS
                        </a>` : ''}`);
            } else {
                this.showResult(resultDiv, 'error',
                    `❌ Диплом не найден<br><br>
                    Диплом с ID ${studentId} не существует в системе.`);
            }
        } catch (error) {
            this.showResult(resultDiv, 'error',
                `❌ Ошибка проверки: ${error.message}`);
        }
    }

    async searchDiploma() {
        const studentId = document.getElementById('searchId').value;
        const resultDiv = document.getElementById('searchResult');

        if (!studentId) {
            this.showResult(resultDiv, 'error', '⚠️ Введите ID студента');
            return;
        }

        this.showResult(resultDiv, 'info', '<i class="fas fa-spinner fa-spin"></i> Поиск...');

        try {
            const response = await fetch(`${this.API_URL}/diploma/${studentId}`);
            const data = await response.json();

            if (response.status === 200) {
                this.showModal('Детали диплома',
                    `<pre>${JSON.stringify(data, null, 2)}</pre>`);
                this.showResult(resultDiv, 'success',
                    `✅ Найдена информация о дипломе #${studentId}`);
            } else {
                this.showResult(resultDiv, 'error',
                    `❌ ${data.error || 'Диплом не найден'}`);
            }
        } catch (error) {
            this.showResult(resultDiv, 'error',
                `❌ Ошибка поиска: ${error.message}`);
        }
    }

    async batchVerify() {
        const idsText = document.getElementById('batchIds').value;
        const resultDiv = document.getElementById('searchResult');

        if (!idsText) {
            this.showResult(resultDiv, 'error', '⚠️ Введите ID через запятую');
            return;
        }

        const ids = idsText.split(',')
            .map(id => id.trim())
            .filter(id => id.length > 0);

        if (ids.length === 0) {
            this.showResult(resultDiv, 'error', '⚠️ Не найдено корректных ID');
            return;
        }

        this.showResult(resultDiv, 'info',
            `<i class="fas fa-spinner fa-spin"></i> Проверка ${ids.length} дипломов...`);

        try {
            const results = [];
            let foundCount = 0;

            for (const id of ids) {
                try {
                    const response = await fetch(`${this.API_URL}/verify/${id}`);
                    const data = await response.json();
                    results.push({ id, ...data });
                    if (data.exists) foundCount++;
                } catch (error) {
                    results.push({ id, error: error.message });
                }
            }

            this.showModal('Результаты массовой проверки',
                `<strong>Проверено:</strong> ${ids.length} дипломов<br>
                <strong>Найдено:</strong> ${foundCount}<br><br>
                <pre>${JSON.stringify(results, null, 2)}</pre>`);

            this.showResult(resultDiv, 'success',
                `✅ Проверено ${ids.length} дипломов, найдено ${foundCount}`);

        } catch (error) {
            this.showResult(resultDiv, 'error',
                `❌ Ошибка массовой проверки: ${error.message}`);
        }
    }

    async refreshSystemStatus() {
        const statusDiv = document.getElementById('systemStatus');
        statusDiv.innerHTML = '<div class="loading"><i class="fas fa-spinner fa-spin"></i> Обновление статуса...</div>';

        try {
            const response = await fetch(`${this.API_URL}/health`);
            const data = await response.json();

            if (response.status === 200) {
                statusDiv.innerHTML = `
                    <h3><i class="fas fa-check-circle" style="color: var(--success-color)"></i> Система работает</h3>
                    <div class="result-content">
                        <strong>Контракт:</strong> ${data.contract_address || 'Не указан'}<br>
                        <strong>Владелец:</strong> ${data.contract_owner || 'Неизвестно'}<br>
                        <strong>Баланс:</strong> ${data.balance_eth || 0} ETH<br>
                        <strong>Сеть:</strong> ${data.network || 'Неизвестно'}<br>
                        <strong>Текущий блок:</strong> #${data.block_number || 0}<br>
                        <strong>Цена газа:</strong> ${data.gas_price_gwei || 0} Gwei
                    </div>`;
            } else {
                statusDiv.innerHTML = `
                    <h3><i class="fas fa-exclamation-circle" style="color: var(--danger-color)"></i> Ошибка API</h3>
                    <p>API вернул ошибку: ${response.status}</p>`;
            }

            this.checkSystemHealth();

        } catch (error) {
            statusDiv.innerHTML = `
                <h3><i class="fas fa-times-circle" style="color: var(--danger-color)"></i> Система не доступна</h3>
                <p>Не удалось подключиться к API.</p>
                <p>Запустите сервер: <code>python backend/app_final_working.py</code></p>`;
        }
    }

    showResult(container, type, message) {
        container.innerHTML = `
            <div class="result ${type}">
                <div class="result-header">
                    ${type === 'success' ? '<i class="fas fa-check-circle"></i>' :
                      type === 'error' ? '<i class="fas fa-exclamation-circle"></i>' :
                      '<i class="fas fa-info-circle"></i>'}
                    ${message.split('<br>')[0]}
                </div>
                <div class="result-content">
                    ${message.split('<br>').slice(1).join('<br>')}
                </div>
            </div>`;
    }

    showModal(title, content) {
        const modal = document.getElementById('detailsModal');
        document.getElementById('modalContent').innerHTML = content;
        modal.classList.add('active');
    }

    closeModal() {
        document.getElementById('detailsModal').classList.remove('active');
    }

    saveRecentAction(type, description, txHash) {
        let actions = JSON.parse(localStorage.getItem('diplomaActions') || '[]');

        actions.unshift({
            type,
            description,
            txHash,
            timestamp: new Date().toLocaleString()
        });

        actions = actions.slice(0, 5);
        localStorage.setItem('diplomaActions', JSON.stringify(actions));
        this.loadRecentActions();
    }

    loadRecentActions() {
        const actionsDiv = document.getElementById('recentActions');
        const actions = JSON.parse(localStorage.getItem('diplomaActions') || '[]');

        if (actions.length === 0) {
            actionsDiv.innerHTML = '<p class="empty-state">Еще не было действий</p>';
            return;
        }

        let html = '';
        actions.forEach(action => {
            html += `
                <div style="padding: 0.5rem; border-bottom: 1px solid #e9ecef; margin-bottom: 0.5rem;">
                    <strong>${action.type}</strong><br>
                    <small>${action.description}</small><br>
                    <small style="color: var(--gray-color);">${action.timestamp}</small>
                </div>`;
        });

        actionsDiv.innerHTML = html;
    }

    clearIssueForm() {
        document.getElementById('issueForm').reset();
        document.getElementById('issueResult').innerHTML = '';
    }
}

// Инициализация при загрузке
document.addEventListener('DOMContentLoaded', () => {
    window.app = new DiplomaApp();

    // Автообновление статуса каждые 30 секунд
    setInterval(() => app.checkSystemHealth(), 30000);
});

// Глобальные функции для onclick
function verifyDiploma() { window.app.verifyDiploma(); }
function searchDiploma() { window.app.searchDiploma(); }
function batchVerify() { window.app.batchVerify(); }
function refreshSystemStatus() { window.app.refreshSystemStatus(); }
function clearIssueForm() { window.app.clearIssueForm(); }
function closeModal() { window.app.closeModal(); }