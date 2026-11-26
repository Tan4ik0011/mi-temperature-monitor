# Мониторинг датчиков Xiaomi Mi Temperature в Grafana

Практическая часть дипломной работы. Python-скрипт считывает температуру, влажность и заряд батареи с датчиков Xiaomi по Bluetooth Low Energy (BLE). Он передаёт показания в Prometheus Pushgateway. Prometheus опрашивает Pushgateway, а Grafana строит графики по данным Prometheus.

```mermaid
flowchart LR
    A["Датчики Xiaomi"] -->|BLE| B["monitor.py"]
    B -->|HTTP| C["Pushgateway"]
    C -->|Сбор метрик| D["Prometheus"]
    D -->|PromQL| E["Grafana"]
```

## Примеры работы

**Grafana** — дашборд из дипломной презентации с температурой и влажностью двух датчиков, разницей температур (ΔT) и временем с последнего обновления данных (Δt).

![Дашборд Grafana с четырьмя графиками](docs/screenshots/grafana-dashboard.png)

Отдельные панели из пояснительной записки: [температура](docs/screenshots/grafana-temperature.png), [влажность](docs/screenshots/grafana-humidity.png), [разница температур](docs/screenshots/grafana-temperature-difference.png) и [актуальность данных](docs/screenshots/grafana-data-freshness.png).

**Pushgateway** — группы метрик двух датчиков, `input` и `output`.

![Группы метрик двух датчиков в Pushgateway](docs/screenshots/pushgateway.png)

## Требования

- Linux с Bluetooth-адаптером и BlueZ для запуска сборщика. В дипломной презентации указаны датчики Xiaomi Mi Temperature and Humidity Monitor 3 (MJWSD05MMC). Сборщик в этом репозитории использует клиент `Lywsd02Client` из пакета [lywsd02](https://pypi.org/project/lywsd02/).
- Python 3, Docker Engine и Docker Compose.
- Для установки зависимости bluepy из исходников на Debian или Ubuntu понадобятся инструменты сборки и заголовки GLib.

## Запуск на Debian или Ubuntu

На Linux-хосте с Bluetooth выполните из корня проекта:

```bash
sudo apt install bluez build-essential libglib2.0-dev python3-venv
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp config.example.yaml config.yaml
```

Замените MAC-адреса в `config.yaml` на адреса своих датчиков. Задайте каждому датчику отдельное значение `instance`. Используйте в `job` и `instance` латинские буквы, цифры, дефисы и подчёркивания.

```bash
docker compose up -d
python monitor.py
```

Сборщик запускается на хосте, где ему доступен Bluetooth. Три контейнера работают отдельно. Их веб-порты доступны локально на хосте.

## Графики в Grafana

1. Откройте `http://localhost:3000` и войдите в Grafana. Для первого входа в новый экземпляр используйте `admin` / `admin`, затем задайте пароль.
2. Добавьте источник данных **Prometheus** с URL `http://prometheus:9090` и нажмите **Save & test**.
3. Создайте по одной панели **Time series** на метрику. Для легенды используйте `{{instance}}`.

| Запрос PromQL | Показание |
| --- | --- |
| `sensor_temperature{job="xiaomi_sensors"}` | Температура, °C |
| `sensor_humidity{job="xiaomi_sensors"}` | Влажность, % |
| `sensor_battery{job="xiaomi_sensors"}` | Заряд батареи, % |

Статус цели `pushgateway` можно проверить на странице `http://localhost:9090/targets`. Если датчик отключился, Pushgateway продолжает отдавать последние полученные значения. Запрос `time() - push_time_seconds{job="xiaomi_sensors"}` показывает, сколько секунд прошло с последней успешной отправки от каждого датчика.

Для остановки сборщика нажмите Ctrl+C. Команда `docker compose down` остановит контейнеры. Данные Prometheus и настройки Grafana сохраняются в томах Docker.
