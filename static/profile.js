document.addEventListener('DOMContentLoaded', () => {
  const token = localStorage.getItem('token');
  const profileInfo = document.getElementById('profileInfo');
  const skillsList = document.getElementById('skillsList');
  const addSkillBtn = document.getElementById('addSkillBtn');
  const memberSince = document.getElementById('memberSince');

  async function loadProfile() {
    try {
      const res = await fetch('/api/users/me', {
        headers: {'Authorization': `Bearer ${token}`}
      });
      const user = await res.json();
      profileInfo.innerHTML = `
        <p><strong>Username:</strong> ${user.username}</p>
        <p><strong>Email:</strong> ${user.email}</p>
        <p><strong>Phone:</strong> ${user.phone || '-'}</p>
        <p><strong>Age:</strong> ${user.age || '-'}</p>
        <p><strong>Major:</strong> ${user.major || '-'}</p>
      `;
      memberSince.textContent = user.created_at ? new Date(user.created_at).toLocaleDateString() : 'N/A';
      renderSkills(user.skills);
    } catch (err) {
      profileInfo.innerHTML = '<p>Error loading profile.</p>';
    }
  }

  function renderSkills(skills) {
    skillsList.innerHTML = '';
    skills.forEach(skill => {
      const li = document.createElement('li');
      li.innerHTML = `
        <span>${skill.name} (${skill.proficiency})</span>
        <button class="remove-skill-btn" data-id="${skill.id}">Remove</button>
      `;
      skillsList.appendChild(li);
    });
    document.querySelectorAll('.remove-skill-btn').forEach(btn => {
      btn.addEventListener('click', async (e) => {
        const skillId = e.target.dataset.id;
        await fetch(`/api/users/me/skills/${skillId}`, {
          method: 'DELETE',
          headers: {'Authorization': `Bearer ${token}`}
        });
        loadProfile();
      });
    });
  }

  addSkillBtn.addEventListener('click', async () => {
    const name = document.getElementById('newSkillName').value.trim();
    const proficiency = document.getElementById('newSkillProficiency').value;
    if (!name) return;
    await fetch('/api/users/me/skills', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ name, proficiency })
    });
    document.getElementById('newSkillName').value = '';
    loadProfile();
  });

  loadProfile();
});