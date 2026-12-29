# Данные и модель

Источник — [KazNERD](https://github.com/IS2AI/KazNERD), Institute of Smart Systems and Artificial Intelligence (ISSAI), Nazarbayev University. Rustem Yeshpanov, Yerbolat Khassanov, Huseyin Atakan Varol. [KazNERD: Kazakh Named Entity Recognition Dataset](https://aclanthology.org/2022.lrec-1.44/), LREC 2022.

Корпус распространяется по [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). В репозитории нет исходных предложений KazNERD в формате IOB2. Из обучающей части убраны метки, слова приведены к нижнему регистру, подсчитаны частоты слов, выбранных пар и буквенных сочетаний. Тестовая часть использована только для проверки.

Производная модель `docs/model.json` распространяется по [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Авторы исходного корпуса не участвовали в создании нормализатора. Список русских слов `data/russian.txt` и проверочные сообщения `data/chat_test.tsv` составлены для этого проекта и вместе с кодом распространяются по MIT.
