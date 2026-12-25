# Physical AI · Яндекс Практикум

**Автор: Зюзюков Егор Евгеньевич** · Спринты 3 и 4 · MuJoCo · Franka Panda

Робот Franka Panda должен захватить куб, поднять его и перенести к цели. В практике 2 я проверил, как на точность доставки влияют длительность обучения и веса награды. В практике 3 сравнил две модели, которые управляют роботом по изображению с камеры, с RL-экспертом, которому доступно состояние симулятора.

| Практика | Итоговый отчёт | Таблица Excel | Код и материалы |
|---|---|---|---|
| 2 · Спринт 3 | [Обучение с подкреплением (PPO)](sprint3/COURSE.md) | [50 эпизодов](sprint3/precision.xlsx) | [Код](sprint3/) · [Видео](sprint3/videos/) · [Логи и модели](sprint3/logs/) |
| 3 · Спринт 4 | [Обучение по демонстрациям (BC)](sprint4/COURSE.md) | [150 эпизодов в шаблоне Практикума](sprint4/logs/lesson6/rollout_results.xlsx) | [Код](sprint4/) · [Датасеты](sprint4/dataset/) · [Логи и модели](sprint4/logs/) |

## Практика 2 · Как награда влияет на доставку куба

**Самую высокую награду получила модель, которая ни разу не доставила куб.** При увеличении веса `robot_target_qpos` рука почти не отклонялась от начальной позы. Поэтому для сравнения моделей с разными функциями награды я использовал долю успешных доставок (SR).

### Результаты и видео

Каждая ссылка в первом столбце открывает видео из десяти эпизодов. `mean_reward` взят из логов обучения. SR измерен после обучения: в конце эпизода расстояние от центра куба до цели должно быть меньше 50 мм. Подъём выше 20 см учитывается отдельно.

| Эксперимент · видео | Что изменилось | `mean_reward` | SR | Время обучения | Поведение робота |
|---|---|---:|---:|---:|---|
| [Baseline](sprint3/videos/baseline.mp4) | Исходные параметры | 1373,47 | 10/10 | 23 мин 25 с | Захватил и доставил куб во всех попытках |
| [Короткое обучение](sprint3/videos/max_iters_500.mp4) | Итерации: 1001 → 500 | 1325,97 | 8/10 | 13 мин 01 с | Поднял куб 10 раз, дважды промахнулся при переносе |
| [Опыт A](sprint3/videos/box_target_strong.mp4) | `box_target`: 8 → 40 | 1004,05 | 0/10 | 24 мин 14 с | Подвёл захват к кубу, но не поднял его |
| [Опыт B](sprint3/videos/qpos_strong.mp4) | `robot_target_qpos`: 0,3 → 30 | 4533,59 | 0/10 | 21 мин 48 с | Почти не двигался |
| [Самостоятельный опыт](sprint3/videos/box_target_zero.mp4) | `box_target`: 8 → 0 | 616,42 | 0/10 | 24 мин 51 с | Сдвигал куб по поверхности без подъёма |

**Цена короткого обучения.** Запуск на 500 итераций занял на 10 минут 24 секунды меньше (−44,4 %). Медианная ошибка доставки выросла с 8,5 до 20,5 мм. Если ужесточить допуск с 50 до 15 мм, у baseline останется 8 успешных попыток из 10, у короткого запуска — только одна. Для пересчёта использованы те же конечные положения куба.

**Самостоятельный опыт.** В [гипотезе до запуска](sprint3/logs/box_target_zero/hypothesis.md) заданы два критерия: после обнуления `box_target` награда снизится хотя бы на 20 %, а робот справится не более чем в трёх эпизодах из десяти. В этом запуске награда снизилась на 55,12 %, доставок не было. [Регистрация гипотезы](sprint3/logs/box_target_zero/preregistration.json).

### Графики, логи и чекпоинты

![Кривые обучения PPO при изменении весов награды](sprint3/charts/reward_comparison_learning_comparison.png)

[Обучение baseline](sprint3/charts/baseline_learning_curve.png) · [1001 и 500 итераций](sprint3/charts/scale_comparison_learning_comparison.png) · [Обнуление box_target](sprint3/charts/box_target_zero_learning_comparison.png)

| Запуск и логи | Финальная модель | Код обучения |
|---|---|---|
| [baseline](sprint3/logs/baseline/) | [model_1000.pt](sprint3/logs/baseline/model_1000.pt) | [train.py](sprint3/train.py) |
| [max_iters_500](sprint3/logs/max_iters_500/) | [model_499.pt](sprint3/logs/max_iters_500/model_499.pt) | [train.py](sprint3/train.py) с `--max_iters 500` |
| [box_target_strong](sprint3/logs/box_target_strong/) | [model_1000.pt](sprint3/logs/box_target_strong/model_1000.pt) | [Снимок кода](sprint3/logs/box_target_strong/train_snapshot.py) |
| [qpos_strong](sprint3/logs/qpos_strong/) | [model_1000.pt](sprint3/logs/qpos_strong/model_1000.pt) | [Снимок кода](sprint3/logs/qpos_strong/train_snapshot.py) |
| [box_target_zero](sprint3/logs/box_target_zero/) | [model_1000.pt](sprint3/logs/box_target_zero/model_1000.pt) | [Снимок кода](sprint3/logs/box_target_zero/train_snapshot.py) |

Во всех пяти запусках использовались 4096 параллельных сред, начальный `learning_rate = 0.001` и `seed = 1`. Для оценки — `seed = 42`. Baseline взят из `my_first_run`. Точная команда не сохранилась, поэтому в [инструкции](sprint3/COURSE.md) приведён эквивалент. Модель на 500 итераций обучалась с нуля. На каждую конфигурацию приходится один запуск обучения.

## Практика 3 · Как робот учится по изображению с камеры

**На одних и тех же 50 стартах модель `bc_10k` доставила куб 45 раз, а `bc_1k` — 29.** Самая заметная разница — число падений куба: 3 у `bc_10k` против 19 у `bc_1k`.

Для `bc_1k` я использовал 1 000 демонстраций и предобученный энкодер ResNet-18. Обучение заняло 100 эпох. Веса `bc_10k`, обученной на 10 000 демонстраций, и RL-эксперта предоставил Практикум.

### Результаты на 50 стартах

Обе BC-модели получают RGB-кадр размером 84 × 84 пикселя. RL-эксперт получает состояние симулятора, включая координаты объектов. Из-за разных входных данных сравнение с экспертом не показывает, какой алгоритм обучения лучше.

| Модель · журнал оценки | Чекпоинт | За 5 с | За 10 с | За 30 с (SR) | Медиана шагов до успеха |
|---|---|---:|---:|---:|---:|
| [bc_1k](sprint4/logs/lesson6/bc_1k.log) | [Эпоха 95](sprint4/logs/bc_1k/checkpoints/best.pt) | 13/50 | 22/50 | 29/50 · 58 % | 111 |
| [bc_10k](sprint4/logs/lesson6/bc_10k.log) | [Эпоха 97](sprint4/logs/bc_10k/checkpoints/best.pt) | 31/50 | 42/50 | 45/50 · 90 % | 63 |
| [RL-эксперт](sprint4/logs/lesson6/rl_expert.log) | [rl_expert.pt](sprint4/checkpoints/rl_expert.pt) | 43/50 | 46/50 | 49/50 · 98 % | 27 |

В этой практике эпизод заканчивается успехом, как только куб оказывается выше 45 см и ближе 5 см к центру цели. При `seed = 999` каждой модели отводилось до 600 шагов по 0,05 с. Результаты за 5 и 10 секунд рассчитаны по тем же эпизодам. В медиану вошли только успешные попытки.

[Результаты по эпизодам](sprint4/logs/lesson6/episodes.csv) · [Зависимость SR от лимита времени в Excel](sprint4/deadlines.xlsx) · [Код расчёта](sprint4/deadlines.py)

### Отчёты по урокам

| Урок | Что проверялось | Материалы |
|---|---|---|
| [3 · Телеуправление](sprint4/logs/lesson3/report.md) | Подход, захват и перенос куба | [Кадры попытки](sprint4/logs/lesson3/manual_frames.png) |
| [4 · Сбор данных](sprint4/logs/lesson4/report.md) | Состав выборок и стартовые положения | [Датасеты](sprint4/dataset/) · [Пять демонстраций эксперта](sprint4/dataset/test_5/videos/observation.images.front/chunk-000/file-000.mp4) |
| [5 · Обучение BC](sprint4/logs/lesson5/report.md) | Ошибка на обучающей и проверочной выборках, выбор эпохи | [TensorBoard](sprint4/logs/lesson5/tensorboard.png) · [Метрики по эпохам](sprint4/logs/lesson5/loss.csv) |
| [6 · Проверка в MuJoCo](sprint4/logs/lesson6/report.md) | Доставки, причины неудач и разбор DAgger | [Заполненный шаблон Excel](sprint4/logs/lesson6/rollout_results.xlsx) |

![Кадры демонстраций из тестового набора](sprint4/logs/lesson4/test_5_frames.png)

## Дополнительные испытания на новых стартах

Эти результаты приведены отдельно от основных заданий. Внутри каждой серии стартовые положения куба и цели совпадают, веса моделей не меняются.

| Вопрос | Наблюдение | Видео и данные |
|---|---|---|
| [Как шум влияет на PPO?](sprint3/RESULTS.md) | С шумом у baseline осталось 5 доставок из 10 вместо 9, у `max_iters_500` — 2 вместо 6. | [Сравнить видео](sprint3/compare.html) · [70 эпизодов в Excel](sprint3/measurements.xlsx) |
| [Какую эпоху bc_10k выбрать при лимите 5 секунд?](sprint4/RESULTS.md) | На 20 стартах с `seed = 2026` эпоха 97 дала 13 успехов, эпоха 100 — 14. На девяти стартах исходы разошлись. Одной дополнительной доставки мало для уверенного выбора. | [Сравнить видео](sprint4/compare.html) · [80 эпизодов в Excel](sprint4/measurements.xlsx) |

Чтобы посмотреть записи рядом, откройте локальный `compare.html` в браузере с поддержкой MP4. Выберите две серии и номер старта. Оранжевая черта отмечает старты, на которых справилась только одна модель.

- **[Спринт 3](sprint3/results/), старт 4.** Сравните baseline с шумом и без него. В этой попытке робот справился только с шумом.
- **[Спринт 4](sprint4/measurements/), старты 2 и 3.** На втором старте куб доставила только [версия эпохи 100](sprint4/measurements/last.mp4), на третьем — только [версия эпохи 97](sprint4/measurements/best.mp4).

При телеуправлении через noVNC команды подавал ИИ-ассистент. Он также провёл 150 дополнительных эпизодов, записал видео и подготовил отчёты. Подробности — в [отчёте о телеуправлении](sprint4/logs/lesson3/report.md) и отчётах о дополнительных испытаниях.

## Как запустить проект

### Скачать данные и модели

Четыре чекпоинта BC, видео и файл Parquet из `train_10k` хранятся в [Git LFS](https://git-lfs.com/). Установите Git LFS перед клонированием. Если репозиторий уже скачан, выполните `git lfs pull` из его корня.

```bash
git lfs install
git clone https://github.com/Last-Huntsman/Physical-AI.git
cd Physical-AI
git lfs pull
```

### Проверить результаты без GPU

Для просмотра отчётов и видео Python не нужен. Для проверки траекторий и начальных состояний установите [uv](https://docs.astral.sh/uv/) и выполните из корня проекта:

```bash
uv run --locked python sprint3/check_traces.py
uv run --locked python sprint4/check_traces.py
```

Для BC проверка также сравнивает первые кадры камеры. Следующие команды декодируют видео, обновляют метки времени, пересоздают четыре аналитические книги Excel и две страницы сравнения. Заполненный шаблон Практикума остаётся без изменений.

```bash
uv run --locked python sprint4/verify_video.py
uv run --locked python sprint3/summary.py
uv run --locked python sprint4/make_viewer.py
uv run --locked python sprint3/analyze.py
uv run --locked python sprint4/deadlines.py
```

### Повторить эксперименты в MuJoCo

На машине с NVIDIA Container Toolkit откройте в Bash каталог `sprint3` или `sprint4` и запустите контейнер:

```bash
bash scripts/run_container.sh --gpu
```

Запускайте контейнеры по очереди, чтобы избежать конфликта портов. Проверьте, что `/workspace` указывает на нужную копию проекта. Для новых записей используйте пустой каталог, а для повторного обучения — отдельную копию проекта.

- **[Инструкции для PPO](sprint3/COURSE.md):** [конфигурация](sprint3/config.py), [обучение](sprint3/train.py), [инференс](sprint3/inference.py).
- **[Инструкции для BC и RL](sprint4/COURSE.md):** [сбор данных](sprint4/collect_data.py), [обучение](sprint4/train_bc.py), [инференс](sprint4/inference.py).

Оба спринта выполнялись на RTX 5070 Ti. На другом оборудовании численная точность и рендеринг могут отличаться. Для проверки на новых стартах меняйте `seed` в копиях `measure.py` и `check_traces.py` и сохраняйте один набор стартов для всех сравниваемых моделей.

## Источники

[Учебный проект PPO](https://github.com/Yandex-Practicum/ap-physicalai-1) · [Учебный проект BC](https://sourcecraft.dev/practicum/ap-physiclaai-3) · [Franka Panda в MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/main/franka_emika_panda) · [Лицензия модели](sprint4/assets/LICENSE)
