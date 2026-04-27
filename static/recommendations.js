document.addEventListener('DOMContentLoaded', () => {
  const recGrid = document.getElementById('recGrid');
  const refreshBtn = document.getElementById('refreshRecBtn');
  const token = localStorage.getItem('token');

  async function loadRecommendations() {
    try {
      const res = await fetch('/api/recommend', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        }
      });
      const data = await res.json();
      if (data.message) {
        recGrid.innerHTML = `<p>${data.message}</p>`;
      } else {
        recGrid.innerHTML = '';
        data.recommendations.forEach(rec => {
          const card = document.createElement('div');
          card.className = 'course-card';
          card.innerHTML = `
            <h3>${rec.title}</h3>
            <p class="instructor">${rec.instructor}</p>
            <p class="desc">${rec.description || ''}</p>
            <div class="skill-tags">${rec.skill_requirements.map(s => `<span class="skill-tag">${s}</span>`).join('')}</div>
            <p class="explanation" style="font-size:0.8rem; color:#28a745;">${rec.explanation} (${rec.match_score})</p>
            <a href="/courses/${rec.id}" class="btn primary">View</a>
          `;
          recGrid.appendChild(card);
        });
      }
    } catch (err) {
      recGrid.innerHTML = '<p>Error loading recommendations.</p>';
    }
  }

  refreshBtn.addEventListener('click', loadRecommendations);
  loadRecommendations();
});