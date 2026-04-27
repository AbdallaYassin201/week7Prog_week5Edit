document.addEventListener('DOMContentLoaded', () => {
  // Login form
  const loginForm = document.getElementById('loginForm');
  if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const email = document.getElementById('email').value;
      const password = document.getElementById('password').value;
      try {
        const res = await fetch('/api/auth/login', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({email, password})
        });
        const data = await res.json();
        if (res.ok) {
          localStorage.setItem('token', data.token);
          localStorage.setItem('user', JSON.stringify(data.user));
          window.location.href = '/courses';
        } else {
          document.getElementById('errorMsg').innerText = data.error;
          document.getElementById('errorMsg').style.display = 'block';
        }
      } catch (err) {
        document.getElementById('errorMsg').innerText = 'Network error';
        document.getElementById('errorMsg').style.display = 'block';
      }
    });
  }

  // Register form
  const registerForm = document.getElementById('registerForm');
  if (registerForm) {
    const skillsContainer = document.getElementById('skillsContainer');
    document.getElementById('addSkillBtn').addEventListener('click', () => {
      const div = document.createElement('div');
      div.className = 'skill-entry';
      div.innerHTML = `
        <input type="text" class="skill-name" placeholder="Skill name" required>
        <select class="proficiency">
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>
        <button type="button" class="remove-skill-btn">✕</button>
      `;
      skillsContainer.appendChild(div);
      // show remove button on all entries if more than one
      updateRemoveButtons();
    });

    skillsContainer.addEventListener('click', (e) => {
      if (e.target.classList.contains('remove-skill-btn')) {
        e.target.parentElement.remove();
        updateRemoveButtons();
      }
    });

    function updateRemoveButtons() {
      const entries = skillsContainer.querySelectorAll('.skill-entry');
      entries.forEach(entry => {
        const btn = entry.querySelector('.remove-skill-btn');
        if (entries.length > 1) btn.style.display = 'inline-block';
        else btn.style.display = 'none';
      });
    }

    registerForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const username = document.getElementById('username').value;
      const email = document.getElementById('email').value;
      const password = document.getElementById('password').value;
      const phone = document.getElementById('phone').value;
      const age = document.getElementById('age').value;
      const major = document.getElementById('major').value;

      const skillEntries = document.querySelectorAll('.skill-entry');
      const skills = [];
      skillEntries.forEach(entry => {
        const name = entry.querySelector('.skill-name').value.trim();
        const proficiency = entry.querySelector('.proficiency').value;
        if (name) skills.push({name, proficiency});
      });

      try {
        const res = await fetch('/api/auth/register', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({username, email, password, phone, age: parseInt(age), major, skills})
        });
        const data = await res.json();
        if (res.ok) {
          localStorage.setItem('token', data.token);
          localStorage.setItem('user', JSON.stringify(data.user));
          window.location.href = '/courses';
        } else {
          document.getElementById('errorMsg').innerText = data.error;
          document.getElementById('errorMsg').style.display = 'block';
        }
      } catch (err) {
        document.getElementById('errorMsg').innerText = 'Network error';
        document.getElementById('errorMsg').style.display = 'block';
      }
    });
  }
});