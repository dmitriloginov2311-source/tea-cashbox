[app]
​Название приложения на экране устройства
​title = Чайная касса
​Имя пакета (уникальный идентификатор)
​package.name = teacashbox
​Домен пакета
​package.domain = org.teashop
​Директория с исходным кодом
​source.dir = .
​Включаемые расширения файлов
​source.include_exts = py,png,jpg,kv,atlas,db,json
​Версия приложения
​version = 1.0.0
​Зависимости Python (Kivy 2.3+, KivyMD 1.2+, sqlite3 встроен)
​requirements = python3,kivy2.3.0,kivymd1.2.0,pillow,sqlite3
​Ориентация экрана: sensor позволяет работать как в портретной (телефон), так и в альбомной (планшет)
​orientation = all
​Полноэкранный режим (0 = показывать статус-бар Android)
​fullscreen = 0
​Разрешения Android (для локальной БД в user_data_dir специальные разрешения не требуются,
​но добавлены базовые для совместимости со старыми версиями Android 8+)
​android.permissions = WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
​Целевой и минимальный API Android (API 26 = Android 8.0, API 33 = Android 13)
​android.api = 33
android.minapi = 26
android.ndk = 25b
​Архитектуры процессоров (современные смартфоны и планшеты)
​android.archs = arm64-v8a,armeabi-v7a
​Разрешить резервное копирование данных приложения
​android.allow_backup = True
​[buildozer]
​Уровень логирования сборки (2 = подробный вывод ошибок)
​log_level = 2
​Предупреждать при запуске от root
​warn_on_root = 1
