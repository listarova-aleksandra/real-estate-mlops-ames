# Что взято за основу

Работа повторяет этапы двух спринтов на другом датасете. Код написан заново под
Ames, но сохранены назначение компонентов и используемые технологии.

- Sprint 1: https://github.com/spolivin/mle-project-sprint-1-v001
  Изученная версия: e97493f293bca13292caa7aa189d606ecb273e0d.
  Airflow DAG: загрузка и очистка; PostgreSQL; DVC stages get_data, fit_model,
  evaluate_model; CatBoost; сериализация модели; S3 remote.
- Sprint 2: https://github.com/spolivin/mle-project-sprint-2-v001
  Изученная версия: f9733fa72954dd49c41f3011992e8c59a8306af0.
  MLflow Tracking и Model Registry; PostgreSQL backend; S3 artifacts;
  генерация признаков и подбор параметров через Optuna.

## Изменения

- Вместо flats/buildings из закрытой базы: исходный файл Ames Housing и две
  таблицы housing.houses_raw, housing.houses_clean. Это дома в США, не квартиры
  в Москве. Цены в долларах, площади в исходных квадратных футах.
- Два ETL-этапа объединены в один Airflow DAG. Таблицы передаются через PostgreSQL,
  а не через DataFrame в XCom. Загружается снимок, повторный запуск не копит дубли.
- Вместо массового IQR-фильтра по всем данным используются только фиксированные
  проверки корректности. Дорогие дома не удаляются по распределению test.
- Вместо случайной кросс-валидации: train 2006-2008, validation 2009, test 2010.
- CatBoost напрямую обрабатывает категории. StandardScaler перед деревьями
  не используется. Два производных признака считаются общей функцией.
- Вместо Yandex Cloud S3: MinIO с S3 API. PostgreSQL, Airflow и MLflow запущены
  через Docker Compose локально. Все опубликованные порты привязаны к localhost.
- Optuna ограничен шестью попытками. AutoFeat и последовательный отбор через
  mlxtend не включены в выполненную часть. Это упрощение объёма второго спринта.
- Telegram-уведомления и облачные ключи оригинального автора не используются.
- Добавлены FastAPI и реальные HTTP-проверки по заданию лабораторной.

## Данные

Dean De Cock (2011). Ames, Iowa: Alternative to the Boston Housing Data as an
End of Semester Regression Project. Journal of Statistics Education, 19(3).
https://doi.org/10.1080/10691898.2011.11889627

Исходный файл: https://jse.amstat.org/v19n3/decock/AmesHousing.txt
Словарь: https://jse.amstat.org/v19n3/decock/DataDocumentation.txt

Скрипт скачивает файл у автора, сверяет SHA-256 и сохраняет локально. Исходные
данные не включаются в Git; DVC хранит их контрольную сумму и локальную копию в
MinIO. Публичный доступ к MinIO не требуется. На другом компьютере данные можно
скачать и весь результат пересчитать без доступа к моим контейнерам.

Отбор признаков: поля сделки Sale Type, Sale Condition и сама цена не подаются
модели на вход. Год и месяц продажи используются только для разбиения. ID
используется для проверок пересечения выборок и отметки cold_start.

## Найденные проблемы запуска

- Старые образы MinIO не скачиваются: Docker Hub возвращает pull access denied,
  Quay возвращает 401, архив бинарного файла возвращает 410. Поэтому MinIO
  собирается из официального исходного кода фиксированного релиза.
- Airflow 2.10 использует SQLAlchemy 1.4. Для его ETL-контейнера сохранён pandas
  2.1.4; ML-контейнер отдельно использует pandas 2.2.3 и SQLAlchemy 2.0.
- DVC 3.59 несовместим с новым pathspec (удалён внутренний _DIR_MARK).
  Закреплены совместимые pathspec 0.12.1, dulwich 0.22.8 и scmrepo 3.3.8.
  Повторная сборка и pip check завершились без конфликтов.
- Схемы миграций Airflow и MLflow используют одно имя таблицы alembic_version.
  Для них созданы разные базы в одном PostgreSQL, а данные домов лежат в третьей.
