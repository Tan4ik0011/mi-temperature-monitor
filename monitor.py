from lywsd02 import Lywsd02Client
import time
import requests
import yaml
from threading import Thread
from queue import Queue
import signal
import sys

# Очередь для безопасной остановки потоков
stop_queue = Queue()

def load_config(config_path="config.yaml"):
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)

def sensor_monitor(mac, job, instance, pushgateway_url, interval):
    client = Lywsd02Client(mac, notification_timeout=300.0)
    
    def push_to_prometheus(temperature, humidity, battery):
        metrics = f"""
# TYPE sensor_temperature gauge
sensor_temperature{{job="{job}", instance="{instance}"}} {temperature}
# TYPE sensor_humidity gauge
sensor_humidity{{job="{job}", instance="{instance}"}} {humidity}
# TYPE sensor_battery gauge
sensor_battery{{job="{job}", instance="{instance}"}} {battery}
"""
        try:
            response = requests.post(
                f"{pushgateway_url}/metrics/job/{job}/instance/{instance}",
                data=metrics,
                timeout=5
            )
            response.raise_for_status()
        except Exception as e:
            print(f"[{instance}] Ошибка отправки метрик: {str(e)}")

    try:
        with client.connect():
            print(f"[{instance}] Подключено к датчику {mac}")
            while stop_queue.empty():
                try:
                    data = client.data
                    push_to_prometheus(data.temperature, data.humidity, client.battery)
                    
                    print(f"[{instance}] Температура: {data.temperature}°C, "
                          f"Влажность: {data.humidity}%, Батарея: {client.battery}%")
                    
                    time.sleep(interval)
                except Exception as e:
                    print(f"[{instance}] Ошибка чтения: {str(e)}")
                    time.sleep(5)  # Пауза перед повторной попыткой
                    
    except Exception as e:
        print(f"[{instance}] Ошибка подключения: {str(e)}")
    finally:
        print(f"[{instance}] Мониторинг остановлен")

def signal_handler(sig, frame):
    print("\nПолучен сигнал остановки...")
    stop_queue.put(True)  # Сообщаем всем потокам остановиться
    sys.exit(0)

def main():
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        config = load_config()
        pushgateway_url = config.get("pushgateway_url", "http://localhost:9091")
        interval = config.get("interval_seconds", 10)
        
        threads = []
        for sensor in config["sensors"]:
            thread = Thread(
                target=sensor_monitor,
                args=(
                    sensor["mac"],
                    sensor.get("job", "xiaomi_sensor"),
                    sensor["instance"],
                    pushgateway_url,
                    interval
                ),
                daemon=True
            )
            thread.start()
            threads.append(thread)
            time.sleep(1)  # Небольшая задержка между запуском потоков
        
        # Ожидаем завершения всех потоков (которого не произойдет без внешнего сигнала)
        for thread in threads:
            thread.join()
            
    except Exception as e:
        print(f"Ошибка в основном потоке: {str(e)}")
        stop_queue.put(True)

if __name__ == "__main__":
    main()
