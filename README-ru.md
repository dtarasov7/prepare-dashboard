# prepare-dashboards

[![Version](https://img.shields.io/badge/version-1.0.0-2ea44f)](CHANGELOG-rus.md)

Скрипт `prepare-dashboards.py` выполняет только локальные преобразования JSON-дашбордов.

## Что делает скрипт

Для каждого JSON-файла:

1. Находит объект дашборда:
   - если файл в формате `{"dashboard": {...}, "meta": {...}}`, изменяется только `dashboard`;
   - иначе изменяется корневой объект.
2. Удаляет из `__inputs` записи datasource для Prometheus (`pluginId=prometheus`, `pluginName=Prometheus`, `name=DS_PROMETHEUS`), чтобы при импорте не требовался ручной выбор datasource.
3. Устанавливает `timezone = "browser"`.
4. Добавляет или обновляет переменную `datasource` в `templating.list`:
   - `type = "datasource"`
   - `query = "prometheus"`
   - `current.text = "prometheus"`
   - `label = "Datasource"`
   - переменная переносится на первое место в списке.
5. Добавляет переменную `interval` (если ее еще нет) в `templating.list` сразу после `datasource`:
   - `type = "custom"`
   - `name = "interval"`
   - значения по умолчанию: `1m, 2m, 5m, 15m, 1h, 6h, 1d`
   - `datasource` привязывается к `"$datasource"`.
6. Нормализует `templating.list[*].datasource`, если переменная ссылается на Prometheus, к виду:

```json
{
  "type": "prometheus",
  "uid": "$datasource"
}
```

7. Рекурсивно переписывает `datasource` по всему JSON (панели, targets и т.д.) к этому же виду.
8. Сохраняет результат в `output-dir`, сохраняя структуру подпапок.

## Запуск

```bash
python prepare-dashboards.py \
  --input-dir ./dashboards \
  --output-dir ./dashboards-prepared \
  --report ./report.json
```

`--report` необязателен.
Обрабатываются все файлы `*.json` рекурсивно внутри `--input-dir`.

## Что попадает в отчет

Если указан `--report`, для каждого файла сохраняются:

- `ok`, `error`
- `prometheus_inputs_removed`
- `timezone_set_to_browser`
- `datasource_variable_added_or_updated`
- `interval_variable_added`
- `templating_prometheus_datasources_normalized`
- `datasource_rewrites`

## Важно

- Все изменения происходят только в JSON-файлах локально.

## Автор

**Tarasov Dmitry**
- Email: dtarasov7@gmail.com

## Атрибуция
Части этого кода были сгенерированы с помощью ассистента
