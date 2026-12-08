# Прошивка плат GemilaiMate

Контроллер — [официальный релиз GaggiMate v1.10.0](https://github.com/jniebuhr/gaggimate/releases/tag/v1.10.0), для чистой установки — [прошивальщик GaggiMate](https://ota.gaggimate.eu/). Дисплей — официальный GaggiMate или GemilaiMate из форка, оба используют BLE-протокол 16. Установка, обновление и откат дисплея описаны в форке: [прошивка](https://github.com/rico-x/GemilaiMate-Firmware/blob/gemilaimate/docs/flashing.md), [переход с ванильного дисплея по USB](https://github.com/rico-x/GemilaiMate-Firmware/blob/gemilaimate/docs/vanilla-to-gemilaimate.md), [релизы](https://github.com/rico-x/GemilaiMate-Firmware/releases).

| Плата | Ожидаемый профиль контроллера |
|---|---|
| Carrier v0.1 | Pro LEGO, ID=3 |
| Shield v0.2.4 | Pro LEGO, ID=3 |
| Compact 0.3.1 | Pro PCB Rev 1.1, ID=4 |

## Контроллер на плате

Перед записью на контроллер убрать с платы питание машины и снять силовые подключения. Подключить по USB только нужное устройство. При USB контроллера на carrier и shield снять JP1, при USB дисплея отключить J9. У Compact диодное объединение питания заменяет JP1, но экран и силовые модули перед первым USB-тестом отключаются. У Compact физическая память 16 MB, оригинальная карта разделов контроллера рассчитана на 8 MB. Перед экспериментами сохранить полный дамп 16 MB. При ручном входе в загрузчик удерживать BOOT, кратко нажать RESET и отпустить BOOT.

Проверки на реальном железе: [протокол Shield](shield-bench-2026-12-01.md), [измерительная часть Compact](compact-bench-2026-12-04.md), [стенд Compact 07.12.2026](compact-bench-2026-12-07.md). Дисплей из форка с официальным контроллером на Compact: [проверка 06.12.2026](validation.md#дисплей-gemilaimate-06122026).

## Архив: GemilaiMate v0.1.0

Собственная прошивка v0.1.0 из `firmware/` на реальный стенд не записывалась. У неё свои BLE-идентификаторы и протокол 5, поэтому controller и display ставятся только парой из этого пакета.

Дальнейшие команды относятся к пакету GemilaiMate v0.1.0. Controller: ESP32-S3 N8R8, 8 MB Flash. Display: LilyGo T-RGB 2.1, 16 MB Flash. Нужны обе сборки GemilaiMate: они используют собственные BLE-идентификаторы. Смешанные пары с другими прошивками не проверены.

Скачать и распаковать текущий `GemilaiMate-v0.1.0-firmware.zip` из Releases. Внутри находятся `flash.py`, `manifest.json`, controller/display и инструкция. Альтернатива - собрать пакет из исходников по docs/development.md.

В каталоге распакованного пакета:

```sh
python3 -m venv .flash-venv
.flash-venv/bin/python -m pip install esptool==4.9.0
.flash-venv/bin/python flash.py controller --port /dev/cu.usbmodemTEST --fresh
.flash-venv/bin/python flash.py display --port /dev/cu.usbmodemTEST --fresh
```

Порт в примере условный: подставить фактический порт одной подключённой платы. Без `--flash` скрипт только проверяет файлы и печатает план; порт не открывается. Для реальной записи добавить `--flash` к команде нужной платы после подготовки стенда. В Windows использовать фактический COM-порт и Python из созданного venv.

`--fresh` записывает bootloader, разметку, OTA-данные, приложение и для дисплея LittleFS. **NVS эта опция не стирает.** Если нужен полный сброс, `--erase-all --fresh` стирает также NVS, Wi-Fi/BLE, настройки, профили и историю. Хеши всех выбранных файлов проверяются до стирания. Без `--fresh` обновляется только app0; применять лишь при соответствующей разметке и OTA-слоте.

Из исходного репозитория можно вызвать `python tools/flash.py controller --package releases/firmware --port ... --fresh`. Проверка прошивальщика: `python tools/test_flash.py`.

Первую запись выполнять на ESP32 отдельно от carrier/кофемашины. При USB контроллера снять JP1; при USB дисплея отключить J9. Проверить схему питания конкретного клона перед объединением USB и внешних 5 В. При необходимости входа в загрузчик: BOOT, RESET, отпустить BOOT. Встроенного сетевого обновления в этой версии нет.

### Compact в архивном пакете

Для Compact 0.3.1 использовать цель `controller-compact` с ID=4 из пакета, собранного из исходников; manifest содержит `board_id: 4`, и flasher отвергает старую Compact-сборку. Старый опубликованный архив не подходит этой плате. Цель `controller` сохраняет ID=3 и GPIO 15/16 для прежнего DevKit; `controller-compact` использует ID=4 и GPIO 43/44.

Физическая Flash N16R8 — 16 MB, совместимая карта разделов — 8 MB. Полный резервный дамп делать на 16 MB. В новой схеме диодное объединение питания заменяет JP1 старого shield, но экран и силовые модули перед первым USB-тестом отключаются. Реальное переключение между официальной и собственной согласованной парой прошивок ещё не испытано.
