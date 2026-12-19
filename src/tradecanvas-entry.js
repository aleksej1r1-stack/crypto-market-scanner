// TradeCanvas is bundled as a browser IIFE for the static GitHub Pages site.
import { ChartWidget } from '@tradecanvas/chart/widget';
import { IndicatorBase, IndicatorValueMap } from '@tradecanvas/chart';

const uk = {
  'toolbar.settings':'Налаштування графіка',
  'toolbar.indicators':'Індикатори',
  'chartType.candlestick':'Свічки',
  'chartType.line':'Лінія',
  'chartType.area':'Область',
  'chartType.bar':'Стовпці',
  'chartType.heikinAshi':'Хейкін-Аші',
  'chartType.hollowCandle':'Порожні свічки',
  'chartType.baseline':'Базова лінія',
  'chartType.volumeCandles':'Свічки обсягу',
  'chartType.equivolume':'Еквіволюми',
  'chartType.hlcArea':'Область HLC',
  'chartType.stepLine':'Ступінчаста лінія',
  'chartType.lineWithMarkers':'Лінія з маркерами',
  'chartType.hiLo':'Максимум–мінімум',
  'chartType.renko':'Ренко',
  'chartType.lineBreak':'Лінійний прорив',
  'chartType.kagi':'Кагі',
  'chartType.pointAndFigure':'Хрестики-нулики',
  'chartType.rangeBars':'Свічки діапазону',
  'settings.title':'Налаштування графіка',
  'settings.tab.style':'Стиль',
  'settings.tab.display':'Відображення',
  'settings.tab.scale':'Шкала',
  'settings.resetToDefaults':'Скинути налаштування',
  'settings.done':'Готово',
  'settings.section.candleColors':'Кольори свічок',
  'settings.section.background':'Тло',
  'settings.upBody':'Тіло зростання',
  'settings.downBody':'Тіло падіння',
  'settings.upWick':'Тінь зростання',
  'settings.downWick':'Тінь падіння',
  'settings.background':'Тло',
  'settings.grid':'Сітка',
  'settings.gridLines':'Лінії сітки',
  'settings.volume':'Обсяг',
  'settings.volumeProfile':'Профіль обсягу',
  'settings.marketProfile':'Профіль ринку (TPO)',
  'settings.marketProfileSplit':'Профіль ринку за сесіями',
  'settings.marketProfileLetters':'Літери профілю ринку',
  'settings.marketProfileBuckets':'Рядки профілю ринку',
  'settings.marketProfileOpacity':'Прозорість профілю ринку',
  'settings.depthHeatmap':'Теплова карта ліквідності',
  'settings.depthHeatmapOpacity':'Прозорість теплової карти',
  'settings.swingMarkers':'Маркери коливань',
  'settings.swingStrength':'Сила коливання',
  'settings.swingStructure':'Структура коливань (HH/HL)',
  'settings.sessionShading':'Затінення торгових сесій',
  'settings.periodLevels':'Рівні попереднього періоду',
  'settings.periodLevelsBasis':'Попередній період',
  'settings.priorDay':'Попередній день (PDH/PDL)',
  'settings.priorWeek':'Попередній тиждень (PWH/PWL)',
  'settings.ohlcLegend':'Легенда OHLC',
  'settings.indicatorValues':'Значення індикаторів на шкалі',
  'settings.barCountdown':'Зворотний відлік свічки',
  'settings.crosshairMode':'Перехрестя',
  'settings.crosshair.magnet':'Магніт',
  'settings.crosshair.normal':'Звичайне',
  'settings.crosshair.hidden':'Приховане',
  'settings.timezone':'Часовий пояс',
  'settings.timezone.local':'Місцевий',
  'settings.timezone.exchange':'Біржовий',
  'settings.numberLocale':'Формат чисел',
  'settings.autoScale':'Автоматичне масштабування',
  'settings.invertScale':'Інвертувати шкалу (Alt+I)',
  'settings.leftScale':'Ліва цінова шкала',
  'settings.priceScale':'Цінова шкала',
  'settings.mainSeries':'Основний ряд',
  'settings.highLowLines':'Лінії максимуму та мінімуму',
  'settings.extendedHours':'Розширені години торгів',
  'settings.boxSize':'Розмір блока',
  'settings.atrPeriod':'Період ATR',
  'settings.lineBreakLines':'Кількість ліній прориву',
  'settings.reversal':'Розворот',
  'settings.reversalType':'Одиниця розвороту',
  'settings.reversalType.percent':'Відсоток',
  'settings.reversalType.price':'Ціна',
  'settings.reversalBoxes':'Блоки розвороту',
  'settings.barRange':'Діапазон',
  'settings.auto':'Автоматично',
  'settings.scale.regular':'Звичайна',
  'settings.scale.logarithmic':'Логарифмічна',
  'settings.scale.percentage':'Відсоткова',
  'settings.scale.indexedTo100':'Індексована до 100',
  'toolbar.exitFullscreen':'Вийти з повного екрана',
  'legend.show':'Показати',
  'legend.hide':'Приховати',
  'legend.settings':'Налаштування',
  'legend.remove':'Видалити',
  'legend.collapse':'Згорнути індикатори',
  'legend.expand':'Показати індикатори',
  'indicatorSettings.title':'Налаштування {name}',
  'indicatorSettings.tab.inputs':'Параметри',
  'indicatorSettings.tab.style':'Стиль',
  'indicatorSettings.tab.levels':'Рівні',
  'indicatorSettings.noInputs':'Цей індикатор не має параметрів для зміни.',
  'indicatorSettings.source.prices':'Ціна',
  'indicatorSettings.source.indicators':'Індикатори',
  'indicatorSettings.lineWidth':'Товщина лінії',
  'indicatorSettings.scale':'Цінова шкала',
  'indicatorSettings.scale.right':'Праворуч (ціна)',
  'indicatorSettings.scale.left':'Ліворуч (власний діапазон)',
  'indicatorSettings.up':'зростання',
  'indicatorSettings.down':'падіння',
  'indicatorSettings.addLevel':'Додати рівень',
  'indicatorSettings.removeLevel':'Видалити рівень',
  'indicatorSettings.noLevels':'Рівнів немає.',
  'indicatorSettings.level':'Рівень',
  'indicatorSettings.close':'Закрити',
  'range.presets':'Видимий діапазон',
  'range.all':'Усе',
  'range.goTo':'Перейти до дати',
  'range.goToSubmit':'Перейти',
  'range.date':'Дата',
  'range.time':'Час',
  'range.cancel':'Скасувати',
  'range.beforeData':'Показано найранішу завантажену свічку',
  'common.close':'Закрити',
  'common.cancel':'Скасувати',
  'common.save':'Зберегти',
  'common.show':'Показати',
  'common.hide':'Приховати',
  'common.lock':'Закріпити',
  'common.unlock':'Відкріпити',
  'common.navigate':'Перемістити',
  'common.open':'Відкрити',
  'common.select':'Вибрати',
  'drawing.cursor':'Курсор',
  'drawing.style':'Стиль малювання та шаблони',
  'drawing.magnet':'Магніт',
  'drawing.magnetOn':'Магніт увімкнено',
  'drawing.magnetOff':'Магніт вимкнено',
  'drawing.eraser':'Гумка: натисніть на об’єкт, щоб видалити',
  'drawing.zoomArea':'Масштаб: виділіть область',
  'drawing.magnetStrong':'Магніт: сильне прилипання',
  'drawing.stay':'Залишатися в режимі малювання',
  'drawing.undo':'Скасувати',
  'drawing.redo':'Повторити',
  'drawing.clearAll':'Очистити все',
  'drawing.pinHint':'Натисніть правою кнопкою, щоб закріпити інструмент',
  'drawingStyle.title':'Стиль малювання',
  'drawingStyle.templates':'Шаблони',
  'drawingStyle.templateName':'Назва шаблону',
  'drawingStyle.noTemplates':'Збережених шаблонів немає',
  'drawingStyle.deleteTemplate':'Видалити шаблон',
  'drawingSettings.tab.style':'Стиль',
  'drawingSettings.tab.options':'Властивості',
  'drawingSettings.tab.coordinates':'Координати',
  'drawingSettings.ok':'Гаразд',
  'drawingSettings.color':'Колір',
  'drawingSettings.lineWidth':'Товщина лінії',
  'drawingSettings.lineStyle':'Тип лінії',
  'drawingSettings.lineStyle.solid':'Суцільна',
  'drawingSettings.lineStyle.dashed':'Штрихова',
  'drawingSettings.lineStyle.dotted':'Пунктирна',
  'drawingSettings.fill':'Заливка',
  'drawingSettings.opacity':'Непрозорість (%)',
  'drawingSettings.text':'Текст',
  'drawingSettings.fontSize':'Розмір шрифту',
  'drawingSettings.saveDefault':'Зберегти як типове',
  'drawingSettings.defaultSaved':'Збережено як типовий стиль для {name}',
  'drawingSettings.levelVisible':'Показувати цей рівень',
  'drawingSettings.levelValue':'Рівень',
  'drawingSettings.levelColor':'Колір рівня',
  'drawingSettings.removeLevel':'Видалити рівень',
  'drawingSettings.addLevel':'Додати рівень',
  'drawingSettings.point':'Точка {n}',
  'drawingSettings.date':'Дата',
  'drawingSettings.time':'Час',
  'drawingSettings.price':'Ціна',
  'drawingOption.extendLeft':'Продовжити ліворуч',
  'drawingOption.extendRight':'Продовжити праворуч',
  'drawingOption.middleLine':'Середня лінія',
  'drawingOption.levels':'Рівні',
  'drawingOption.reverse':'Розвернути',
  'drawingOption.showLevels':'Показувати рівні',
  'drawingOption.showPrices':'Показувати ціни',
  'drawingOption.labelPosition':'Підписи',
  'drawingOption.labelPosition.left':'Ліворуч',
  'drawingOption.labelPosition.right':'Праворуч',
  'drawingOption.background':'Тло',
  'drawingMenu.label':'Малювання',
  'drawingMenu.settings':'Налаштування…',
  'drawingMenu.front':'На передній план',
  'drawingMenu.forward':'На один рівень уперед',
  'drawingMenu.backward':'На один рівень назад',
  'drawingMenu.back':'На задній план',
  'drawingMenu.group':'Згрупувати',
  'drawingMenu.ungroup':'Розгрупувати',
  'drawingMenu.duplicate':'Дублювати',
  'drawingMenu.delete':'Видалити',
  'chartMenu.label':'Графік',
  'chartMenu.addAlert':'Додати сповіщення на рівні {price}',
  'chartMenu.alertAdded':'Сповіщення додано на рівні {price}',
  'chartMenu.horizontalLine':'Горизонтальна лінія на рівні {price}',
  'chartMenu.resetView':'Скинути вигляд графіка',
  'chartMenu.resetTimeScale':'Скинути часову шкалу',
  'chartMenu.hideDrawings':'Приховати малюнки',
  'chartMenu.showDrawings':'Показати малюнки',
  'chartMenu.removeDrawings':'Видалити малюнки',
  'chartMenu.settings':'Налаштування…',
  'chartMenu.invertScale':'Інвертувати шкалу',
  'chartMenu.goToDate':'Перейти до дати…',
  'toolGroup.lines':'Лінії',
  'toolGroup.horizontalVertical':'Горизонтальні / вертикальні',
  'toolGroup.channels':'Канали',
  'toolGroup.fibonacci':'Фібоначчі',
  'toolGroup.shapes':'Фігури',
  'toolGroup.gannPitchforks':'Ганн і вила',
  'toolGroup.patterns':'Моделі',
  'toolGroup.measure':'Вимірювання',
  'toolGroup.annotation':'Анотації',
  'toolGroup.forecasting':'Прогнозування',
  'toolGroup.brushes':'Пензлі',
  'toolGroup.cycles':'Цикли',
  'toolGroup.elliott':'Хвилі Елліотта',
  'tool.trendLine':'Лінія тренду',
  'tool.ray':'Промінь',
  'tool.extendedLine':'Продовжена лінія',
  'tool.horizontalLine':'Горизонтальна лінія',
  'tool.horizontalRay':'Горизонтальний промінь',
  'tool.verticalLine':'Вертикальна лінія',
  'tool.crossLine':'Перехресна лінія',
  'tool.parallelChannel':'Паралельний канал',
  'tool.regressionChannel':'Регресійний канал',
  'tool.fibRetracement':'Корекція Фібоначчі',
  'tool.fibExtension':'Розширення Фібоначчі',
  'tool.fibChannel':'Канал Фібоначчі',
  'tool.rectangle':'Прямокутник',
  'tool.circle':'Коло',
  'tool.ellipse':'Еліпс',
  'tool.triangle':'Трикутник',
  'tool.pitchfork':'Вила Ендрюса',
  'tool.gannFan':'Віяло Ганна',
  'tool.priceRange':'Ціновий діапазон',
  'tool.dateRange':'Діапазон дат',
  'tool.dateAndPriceRange':'Діапазон дат і цін',
  'tool.measure':'Вимірювання',
  'tool.text':'Текст',
  'tool.priceLabel':'Цінова позначка',
  'tool.arrow':'Стрілка',
  'tool.riskReward':'Довга / коротка позиція',
  'tool.anchoredVWAP':'Закріплений VWAP',
  'tool.note':'Нотатка',
  'tool.callout':'Виноска',
  'tool.brush':'Пензель',
  'tool.highlighter':'Маркер',
  'tool.path':'Контур',
  'tool.polyline':'Ламана лінія',
  'tool.curve':'Крива',
  'tool.arc':'Дуга',
  'tool.forecast':'Прогноз',
  'tool.projection':'Проєкція',
  'tool.barsPattern':'Модель свічок',
  'status.connecting':'Підключення…',
  'status.live':'У реальному часі',
  'status.noUpdates':'Немає оновлень ціни',
  'status.delayed':'Затримка {minutes} хв',
  'status.connectionFailed':'Не вдалося підключитися',
  'status.loading':'Завантаження графіка…',
  'history.loading':'Завантаження історії свічок…',
  'history.failed':'Не вдалося завантажити старіші свічки',
  'settings.tab.symbol':'Символ',
  'settings.tab.statusLine':'Рядок стану',
  'settings.tab.scales':'Шкали',
  'settings.tab.appearance':'Вигляд',
  'settings.tab.layers':'Шари',
  'settings.tab.trading':'Торгівля',
  'settings.template':'Шаблон',
  'settings.section.axes':'Осі',
  'settings.saveTemplate':'Зберегти як шаблон…',
  'settings.saveTemplateTitle':'Зберегти шаблон графіка',
  'settings.templatePlaceholder':'Мій графік',
  'settings.section.lastPrice':'Остання ціна',
  'settings.horizontal':'Горизонтальна',
  'settings.vertical':'Вертикальна',
  'settings.verticalAtPeriods':'Вертикальні лінії лише на початку періодів',
  'settings.scaleLines':'Лінії',
  'settings.priceLine':'Цінова лінія',
  'settings.paneSeparator':'Роздільник панелей',
  'settings.legendText':'Текст легенди',
  'settings.up':'Зростання',
  'settings.down':'Падіння',
  'settings.aboveBase':'Вище базового рівня',
  'settings.belowBase':'Нижче базового рівня',
  'settings.areaTop':'Верхня заливка',
  'settings.areaBottom':'Нижня заливка',
  'settings.paneBackground':'Тло панелі',
  'settings.paneTitles':'Назви панелей',
  'settings.legendLabels':'Підписи легенди',
  'settings.watermark':'Водяний знак',
  'settings.labelBackground':'Тло підпису',
  'settings.labelText':'Текст підпису',
  'settings.labelChange':'Зміна від останньої ціни',
  'settings.limitColors':'Кольори денних граничних значень',
  'settings.sessionBreaks':'Межі торгових сесій',
  'settings.section.orders':'Ордери та позиції',
  'settings.profit':'Прибуток',
  'settings.loss':'Збиток',
  'settings.section.signals':'Маркери сигналів',
  'settings.section.tradeZones':'Торгові зони',
  'settings.openTrade':'Відкрита позиція',
  'settings.handles':'Маркери виділення',
  'settings.depthHeatmapNote':'Формується відтепер: один стовпець на свічку, поки графік відкритий',
  'settings.outlinedValues':'Значення індикаторів з обведенням',
  'settings.alignAxisLabels':'Без накладання підписів',
  'settings.crosshairCursor':'Курсор',
  'settings.smoothingLength':'Період згладжування',
  'settings.footprintRowSize':'Розмір рядка',
  'settings.footprintCells':'Комірки',
  'settings.footprintCells.bidAsk':'Bid × Ask',
  'settings.footprintCells.delta':'Дельта',
  'settings.footprintImbalance':'Коефіцієнт дисбалансу',
  'settings.footprintTotals':'Підсумки під кожною свічкою',
  'settings.numberAtLeast':'Не менше {min}',
  'settings.numberWhole':'Ціле число від {min} до {max}',
  'drawing.cursors':'Типи курсора',
  'drawing.cursorCross':'Перехрестя',
  'drawing.cursorDot':'Точка',
  'drawing.cursorArrow':'Стрілка',
  'drawing.tools':'Інструменти малювання',
  'drawing.pinFavorite':'Закріпити в обраному',
  'drawing.lockAll':'Заблокувати всі малюнки',
  'drawing.hideAll':'Приховати всі малюнки',
  'drawingSettings.tab.text':'Текст',
  'drawingSettings.tab.visibility':'Видимість',
  'drawingSettings.line':'Лінія',
  'drawingSettings.lineEnds':'Кінці лінії',
  'drawingSettings.lineEnd.normal':'Звичайний',
  'drawingSettings.lineEnd.arrow':'Стрілка',
  'drawingSettings.bold':'Жирний',
  'drawingSettings.italic':'Курсив',
  'drawingSettings.textColor':'Колір тексту',
  'drawingSettings.align':'Вирівнювання',
  'drawingSettings.align.left':'Ліворуч',
  'drawingSettings.align.center':'По центру',
  'drawingSettings.align.right':'Праворуч',
  'drawingSettings.vAlign':'Вертикальне вирівнювання',
  'drawingSettings.vAlign.top':'Угорі',
  'drawingSettings.vAlign.middle':'Посередині',
  'drawingSettings.vAlign.bottom':'Унизу',
  'drawingSettings.background':'Тло',
  'drawingSettings.backgroundColor':'Колір тла',
  'drawingSettings.border':'Межа',
  'drawingSettings.borderColor':'Колір межі',
  'drawingSettings.wrap':'Перенесення тексту',
  'drawingSettings.wrapWidth':'Ширина перенесення',
  'drawingSettings.saveTemplateTitle':'Зберегти шаблон малювання',
  'drawingOption.reversed':'У зворотному напрямку',
  'drawingOption.leftEnd':'Лівий кінець',
  'drawingOption.rightEnd':'Правий кінець',
  'drawingOption.showMiddlePoint':'Показувати середню точку',
  'drawingOption.showPriceRange':'Показувати ціновий діапазон',
  'drawingOption.showBarsRange':'Показувати діапазон свічок',
  'drawingOption.showDateRange':'Показувати діапазон дати й часу',
  'drawingOption.showAngle':'Показувати кут',
  'drawingOption.alwaysShowStats':'Завжди показувати статистику',
  'drawingOption.statsPosition':'Розташування статистики',
  'drawingOption.statsPosition.left':'Ліворуч',
  'drawingOption.statsPosition.center':'По центру',
  'drawingOption.statsPosition.right':'Праворуч',
  'drawingOption.showPrice':'Показувати ціну',
  'drawingOption.showTime':'Показувати час',
  'drawingOption.trendLine':'Лінія тренду',
  'drawingOption.oneColor':'Використовувати один колір',
  'drawingOption.rewardRatio':'Співвідношення прибутку до ризику',
  'drawingOption.accountSize':'Розмір рахунку',
  'drawingOption.riskMode':'Ризик як',
  'drawingOption.riskMode.percent':'Відсоток від рахунку',
  'drawingOption.riskMode.amount':'Сума',
  'drawingOption.risk':'Ризик',
  'drawingOption.qtyDecimals':'Знаків після коми для кількості',
  'drawingOption.showOutcome':'Показувати угоду на свічках',
  'drawingOption.showLabels':'Показувати підписи',
  'drawingOption.showText':'Показувати текст',
  'drawingOption.direction':'Напрямок',
  'drawingOption.direction.up':'Угору',
  'drawingOption.direction.down':'Униз',
  'drawingOption.direction.left':'Ліворуч',
  'drawingOption.direction.right':'Праворуч',
  'drawingOption.size':'Розмір',
  'drawingOption.glyph':'Піктограма',
  'drawingOption.glyph.star':'Зірка',
  'drawingOption.glyph.heart':'Серце',
  'drawingOption.glyph.check':'Прапорець',
  'drawingOption.glyph.cross':'Хрестик',
  'drawingOption.glyph.circle':'Коло',
  'drawingOption.glyph.triangleUp':'Трикутник угору',
  'drawingOption.glyph.triangleDown':'Трикутник униз',
  'drawingOption.glyph.bolt':'Блискавка',
  'drawingOption.arrowEnd':'Стрілка на кінці',
  'drawingOption.fullCircles':'Повні кола',
  'drawingOption.clockwise':'За годинниковою стрілкою',
  'drawingOption.arcs':'Дуги',
  'drawingOption.degree':'Ступінь хвилі',
  'drawingOption.degree.primary':'Основний',
  'drawingOption.degree.intermediate':'Проміжний',
  'drawingOption.degree.minor':'Малий',
  'drawingOption.degree.minute':'Хвилинний',
  'drawingOption.mode':'Відображати як',
  'drawingOption.mode.bars':'Стовпці',
  'drawingOption.mode.line':'Лінія',
  'drawingOption.mode.highLow':'Максимум–мінімум',
  'drawingOption.mirrored':'Дзеркально',
  'drawingOption.flipped':'Перевернуто',
  'chartMenu.buyLimit':'Лімітна купівля на рівні {price}',
  'chartMenu.buyStop':'Стоп-купівля на рівні {price}',
  'chartMenu.sellLimit':'Лімітний продаж на рівні {price}',
  'chartMenu.sellStop':'Стоп-продаж на рівні {price}',
  'chartMenu.orderTicket':'Новий ордер…',
  'chartMenu.paneLog':'Логарифмічна шкала',
  'chartMenu.paneInvert':'Інвертувати шкалу',
  'chartMenu.panePercent':'Відсоткова шкала',
  'chartMenu.exportData':'Експортувати дані (CSV)',
  'chartMenu.paste':'Вставити',
  'chartMenu.removeIndicators':'Видалити індикатори',
  'chartMenu.resetPriceScale':'Скинути цінову шкалу',
  'chartMenu.labels':'Підписи',
  'chartMenu.lines':'Лінії',
  'chartMenu.lastPriceLine':'Лінія останньої ціни',
  'drawingSettings.addAlert':'Додати сповіщення',
  'drawingSettings.alertAdded':'Сповіщення додано: перетин ціни {name}',
  'tool.infoLine':'Інформаційна лінія',
  'tool.trendAngle':'Кут тренду',
  'tool.disjointChannel':'Розділений канал',
  'tool.flatTopBottom':'Плоска вершина / основа',
  'tool.fibTimeZones':'Часові зони Фібоначчі',
  'tool.fibSpeedResistanceFan':'Віяло швидкості та опору Фібоначчі',
  'tool.rotatedRectangle':'Повернутий прямокутник',
  'tool.schiffPitchfork':'Вила Шиффа',
  'tool.modifiedSchiffPitchfork':'Модифіковані вила Шиффа',
  'tool.gannBox':'Коробка Ганна',
  'tool.cyclicLines':'Циклічні лінії',
  'tool.xabcdPattern':'Модель XABCD',
  'tool.abcdPattern':'Модель ABCD',
  'tool.headAndShoulders':'Голова і плечі',
  'tool.elliottWave':'Хвиля Елліотта',
  'tool.volumeProfileRange':'Профіль обсягу фіксованого діапазону',
  'tool.flag':'Прапорець',
  'tool.arrowMark':'Стрілкова позначка',
  'tool.icon':'Піктограма',
  'tool.signpost':'Вказівник',
  'tool.balloon':'Виноска-бульбашка',
  'tool.anchoredText':'Закріплений текст',
  'tool.anchoredNote':'Закріплена нотатка',
  'tool.fibCircles':'Кола Фібоначчі',
  'tool.fibSpiral':'Спіраль Фібоначчі',
  'tool.fibArcs':'Дуги швидкості та опору Фібоначчі',
  'tool.fibWedge':'Клин Фібоначчі',
  'tool.pitchfan':'Віяло вил',
  'tool.gannSquare':'Квадрат Ганна',
  'tool.elliottImpulse':'Імпульсна хвиля Елліотта',
  'tool.elliottCorrection':'Корекційна хвиля Елліотта',
  'tool.elliottTriangle':'Трикутна хвиля Елліотта',
  'tool.elliottDoubleCombo':'Подвійна комбінована хвиля Елліотта',
  'tool.elliottTripleCombo':'Потрійна комбінована хвиля Елліотта',
  'tool.threeDrives':'Модель «Три рухи»',
  'tool.cypherPattern':'Модель «Сайфер»',
  'tool.timeCycles':'Часові цикли',
  'tool.sineLine':'Синусоїда'
};

class CryptoScannerKDJ extends IndicatorBase {
  descriptor = {
    id: 'cspKdj',
    name: 'KDJ (9, 3, 3)',
    shortName: 'KDJ',
    placement: 'panel',
    defaultConfig: {},
    plots: [
      { key: 'k', title: 'K', color: 0 },
      { key: 'd', title: 'D', color: 1 },
      { key: 'j', title: 'J', color: 2 }
    ],
    levels: [20, 80],
    defaultStyle: {
      colors: ['#42e5f5', '#7ea8ff', '#f4bd63'],
      lineWidths: [1.8, 1.8, 1.8]
    }
  };

  calculate(data) {
    const values = new IndicatorValueMap();
    let k = 50;
    let d = 50;
    const series = data.map((bar, index) => {
      if (index < 8) return null;
      const window = data.slice(index - 8, index + 1);
      const high = Math.max(...window.map(item => item.high));
      const low = Math.min(...window.map(item => item.low));
      const rsv = high === low ? 50 : ((bar.close - low) / (high - low)) * 100;
      k = (2 * k + rsv) / 3;
      d = (2 * d + k) / 3;
      const point = { k, d, j: 3 * k - 2 * d };
      values.set(bar.time, point);
      return point;
    });
    return { values, series };
  }
}

function registerKDJ(chart) {
  chart.registerIndicator(new CryptoScannerKDJ());
}

// Native wheel handling varies with the host page's scroll policy. Keep desktop
// zoom on the chart itself and ease toward a small target range on each wheel tick.
function attachSmoothWheelZoom(host, chart) {
  let targetSpan = null;
  let anchor = null;
  let frame = 0;
  let animating = false;
  let disposed = false;

  const schedule = () => {
    if (!frame && !animating && !disposed) frame = requestAnimationFrame(() => {
      frame = 0;
      void animate();
    });
  };

  const onWheel = event => {
    const path = typeof event.composedPath === 'function' ? event.composedPath() : [];
    if (!host.contains(event.target) && !path.includes(host)) return;
    const range = chart.getVisibleTimeRange();
    if (!range || !Number.isFinite(range.from) || !Number.isFinite(range.to)) return;
    const span = range.to - range.from;
    if (!(span > 0)) return;

    event.preventDefault();
    event.stopPropagation();
    let delta = event.deltaY;
    if (event.deltaMode === 1) delta *= 16;
    else if (event.deltaMode === 2) delta *= Math.max(1, host.clientHeight);

    if (targetSpan === null) {
      targetSpan = span;
      anchor = (range.from + range.to) / 2;
    }
    targetSpan = Math.min(span * 100, Math.max(span / 100, targetSpan * Math.exp(delta * 0.00035)));
    schedule();
  };

  async function animate() {
    if (disposed || targetSpan === null || animating) return;
    animating = true;
    const range = chart.getVisibleTimeRange();
    if (!range || !Number.isFinite(range.from) || !Number.isFinite(range.to)) {
      targetSpan = null;
      anchor = null;
      animating = false;
      return;
    }
    const currentSpan = range.to - range.from;
    const nextSpan = currentSpan + (targetSpan - currentSpan) * 0.28;
    try {
      await chart.setVisibleRange({ from: anchor - nextSpan / 2, to: anchor + nextSpan / 2 });
    } finally {
      animating = false;
    }
    if (disposed) return;
    const applied = chart.getVisibleTimeRange();
    const appliedSpan = applied && applied.to - applied.from;
    if (Number.isFinite(appliedSpan) && targetSpan !== null && Math.abs(targetSpan - appliedSpan) / targetSpan > 0.001) {
      schedule();
    } else {
      targetSpan = null;
      anchor = null;
    }
  }

  document.addEventListener('wheel', onWheel, { passive: false, capture: true });
  return () => {
    disposed = true;
    document.removeEventListener('wheel', onWheel, true);
    if (frame) cancelAnimationFrame(frame);
    frame = 0;
    targetSpan = null;
    anchor = null;
  };
}

export { ChartWidget, registerKDJ, attachSmoothWheelZoom, uk };
