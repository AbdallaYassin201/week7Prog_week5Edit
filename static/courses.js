document.addEventListener('DOMContentLoaded', () => {
  const token = localStorage.getItem('token');

  // ---------------- Course List Page ----------------
  const coursesGrid = document.getElementById('coursesGrid');
  if (coursesGrid) {
    let currentPage = 1;
    const searchInput = document.getElementById('searchInput');
    const skillFilter = document.getElementById('skillFilter');
    const instructorFilter = document.getElementById('instructorFilter');
    const sortSelect = document.getElementById('sortSelect');

    async function loadCourses(page = 1) {
      const q = searchInput.value;
      const skill = skillFilter.value;
      const instructor = instructorFilter.value;
      const sort = sortSelect.value;
      const limit = 12;
      const url = new URL('/api/courses', window.location.origin);
      url.searchParams.set('page', page);
      url.searchParams.set('limit', limit);
      if (q) url.searchParams.set('q', q);
      if (skill) url.searchParams.set('skill', skill);
      if (instructor) url.searchParams.set('instructor', instructor);
      url.searchParams.set('sort', sort);

      try {
        const res = await fetch(url, {
          headers: token ? {'Authorization': `Bearer ${token}`} : {}
        });
        const data = await res.json();
        renderCourses(data.courses);
        renderPagination(data.pages, data.current_page);
        populateFilters(data.courses); // optional: extract unique skills/instructors
      } catch (err) {
        coursesGrid.innerHTML = '<p>Error loading courses.</p>';
      }
    }

    function renderCourses(courses) {
      coursesGrid.innerHTML = '';
      courses.forEach(course => {
        const card = document.createElement('div');
        card.className = 'course-card';
        card.innerHTML = `
          <h3>${course.title}</h3>
          <p class="instructor">by ${course.instructor}</p>
          <p class="desc">${course.description || ''}</p>
          <div class="skill-tags">
            ${course.skill_requirements.map(s => `<span class="skill-tag">${s}</span>`).join('')}
          </div>
          <a href="/courses/${course.id}" class="btn primary">View Details</a>
        `;
        coursesGrid.appendChild(card);
      });
    }

    function renderPagination(totalPages, current) {
      const pagination = document.getElementById('pagination');
      pagination.innerHTML = '';
      for (let i = 1; i <= totalPages; i++) {
        const btn = document.createElement('button');
        btn.innerText = i;
        btn.className = (i === current) ? 'active' : '';
        btn.addEventListener('click', () => {
          currentPage = i;
          loadCourses(i);
        });
        pagination.appendChild(btn);
      }
    }

    function populateFilters(courses) {
      // Simple static population could be done with a global list; for now we ignore
      // In production you'd fetch unique filters from backend.
    }

    document.getElementById('searchBtn').addEventListener('click', () => loadCourses(1));
    skillFilter.addEventListener('change', () => loadCourses(1));
    instructorFilter.addEventListener('change', () => loadCourses(1));
    sortSelect.addEventListener('change', () => loadCourses(1));

    // Initial load
    loadCourses(1);
  }

  // ---------------- Course Detail Page ----------------
  const courseDetail = document.getElementById('courseDetail');
  if (courseDetail && typeof courseId !== 'undefined') {
    async function loadDetail() {
      try {
        const res = await fetch(`/api/courses/${courseId}`, {
          headers: token ? {'Authorization': `Bearer ${token}`} : {}
        });
        const data = await res.json();
        const course = data.course;
        courseDetail.innerHTML = `
          <h1>${course.title}</h1>
          <p class="instructor">Instructor: ${course.instructor}</p>
          <div class="description">${course.description}</div>
          <div class="skill-tags" style="margin-top:1rem;">
            ${course.skill_requirements.map(s => `<span class="skill-tag">${s}</span>`).join('')}
          </div>
          <button class="btn primary" style="margin-top:1rem;">Enroll (Demo)</button>
        `;
        const relatedGrid = document.getElementById('relatedGrid');
        relatedGrid.innerHTML = '';
        data.related_courses.forEach(rc => {
          const card = document.createElement('div');
          card.className = 'course-card';
          card.innerHTML = `
            <h3>${rc.title}</h3>
            <p class="instructor">${rc.instructor}</p>
            <div class="skill-tags">${rc.skill_requirements.map(s => `<span class="skill-tag">${s}</span>`).join('')}</div>
            <a href="/courses/${rc.id}" class="btn secondary">View</a>
          `;
          relatedGrid.appendChild(card);
        });
      } catch (err) {
        courseDetail.innerHTML = '<p>Error loading course.</p>';
      }
    }
    loadDetail();
  }
});