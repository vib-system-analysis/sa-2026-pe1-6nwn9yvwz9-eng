const analyze = document.querySelector('#analyze');
const status = document.querySelector('#status');
const problems = document.querySelector('#problems');

analyze.addEventListener('click', () => {
  const text = document.querySelector('#reviews').value;
  try {
    const reviews = JSON.parse(text);
    if (
      !Array.isArray(reviews) ||
      reviews.length === 0 ||
      reviews.length > 100
    ) {
      throw new Error('Нужен массив от 1 до 100 отзывов');
    }
    status.textContent = 'Прототип: демо-результат принят по локальной схеме';
    problems.innerHTML =
      '<tr><td>Доставка и срок получения</td><td>1 из ' +
      reviews.length +
      '</td><td>medium</td><td>0.35</td></tr>';
  } catch (error) {
    status.textContent = 'Ошибка: ' + error.message;
  }
});
