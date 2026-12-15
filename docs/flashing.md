# Прошивка плат GemilaiMate

Контроллер — [официальный релиз GaggiMate v1.10.0](https://github.com/jniebuhr/gaggimate/releases/tag/v1.10.0), для чистой установки — [прошивальщик GaggiMate](https://ota.gaggimate.eu/). Дисплей — официальный GaggiMate или GemilaiMate из форка, оба используют BLE-протокол 16. Установка, обновление и откат дисплея описаны в форке: [прошивка](https://github.com/rico-x/GemilaiMate-Firmware/blob/gemilaimate/docs/flashing.md), [переход с ванильного дисплея по USB](https://github.com/rico-x/GemilaiMate-Firmware/blob/gemilaimate/docs/vanilla-to-gemilaimate.md), [релизы](https://github.com/rico-x/GemilaiMate-Firmware/releases).

| Плата | Ожидаемый профиль контроллера |
|---|---|
| Carrier v0.1 | Pro LEGO, ID=3 |
| Shield v0.2.4 | Pro LEGO, ID=3 |
| Compact 0.3.1 | Pro PCB Rev 1.1, ID=4 |

## Контроллер на плате

Перед записью на контроллер убрать с платы питание машины и снять силовые подключения. Подключить по USB только нужное устройство. При USB контроллера на carrier и shield снять JP1, при USB дисплея отключить J9. У Compact диодное объединение питания заменяет JP1, но экран и силовые модули перед первым USB-тестом отключаются. У Compact физическая память 16 MB, оригинальная карта разделов контроллера рассчитана на 8 MB. Перед экспериментами сохранить полный дамп 16 MB. При ручном входе в загрузчик удерживать BOOT, кратко нажать RESET и отпустить BOOT.

Проверки на реальном железе: [протокол Shield](shield-bench-2026-12-01.md), [измерительная часть Compact](compact-bench-2026-12-04.md), [стенд Compact 07.12.2026](compact-bench-2026-12-07.md), [запись обеих прошивок из форка и проверка 15.12.2026](compact-bench-2026-12-15.md). Дисплей из форка с официальным контроллером на Compact: [проверка 06.12.2026](validation.md#дисплей-gemilaimate-06122026).
