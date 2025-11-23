document.addEventListener('DOMContentLoaded', function() {
    // Находим чекбоксы
    const masterCheckbox = document.getElementById('master');
    const landlordCheckbox = document.getElementById('landlord');

    // Находим контейнеры с дополнительными полями
    const masterFields = document.getElementById('master-fields');
    const landlordFields = document.getElementById('landlord-fields');

    // Функция, которая будет проверять состояние чекбоксов и показывать/скрывать поля
    function toggleFields() {
        // Проверяем чекбокс "Мастер"
        if (masterCheckbox.checked) {
            masterFields.style.display = 'flex'; // Если выбран, показываем
        } else {
            masterFields.style.display = 'none'; // Если не выбран, скрываем
        }

        // Проверяем чекбокс "Арендодатель"
        if (landlordCheckbox.checked) {
            landlordFields.style.display = 'flex'; // Если выбран, показываем
        } else {
            landlordFields.style.display = 'none'; // Если не выбран, скрываем
        }
    }

    // Добавляем "слушателей" на оба чекбокса.
    // Как только состояние меняется (клик), вызывается функция toggleFields
    masterCheckbox.addEventListener('change', toggleFields);
    landlordCheckbox.addEventListener('change', toggleFields);
});