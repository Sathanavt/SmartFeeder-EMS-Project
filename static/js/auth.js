/**
 * SmartFeeder - Authentication & User Management Module
 */

const Auth = {
  currentUser: null,
  users: [],

  init() {
    this.loadUsers();
    this.checkSession();
  },

  loadUsers() {
    const saved = localStorage.getItem('smartfeeder_users');
    if (saved) {
      try {
        this.users = JSON.parse(saved);
        return;
      } catch (e) {
        console.error('Error parsing stored users', e);
      }
    }

    // Default users
    this.users = [
      {
        id: 'usr-1',
        username: 'admin',
        password: 'admin123',
        name: 'Chief Grid Controller',
        role: 'Administrator',
        status: 'Active',
        created_at: '2026-08-01 08:00:00'
      },
      {
        id: 'usr-2',
        username: 'operator',
        password: 'operator123',
        name: 'Substation Shift Engineer',
        role: 'Operator',
        status: 'Active',
        created_at: '2026-08-02 09:30:00'
      },
      {
        id: 'usr-3',
        username: 'analyst',
        password: 'analyst123',
        name: 'Renewables & Forecasting Analyst',
        role: 'Analyst',
        status: 'Active',
        created_at: '2026-08-03 10:15:00'
      }
    ];
    this.saveUsers();
  },

  saveUsers() {
    localStorage.setItem('smartfeeder_users', JSON.stringify(this.users));
  },

  checkSession() {
    const session = localStorage.getItem('smartfeeder_session');
    if (session) {
      try {
        const usr = JSON.parse(session);
        // Verify user still exists and is active
        const match = this.users.find(u => u.username === usr.username && u.status === 'Active');
        if (match) {
          this.currentUser = match;
          return true;
        }
      } catch (e) {
        console.error('Session error', e);
      }
    }
    this.currentUser = null;
    return false;
  },

  login(username, password) {
    const trimmed = (username || '').trim().toLowerCase();
    const user = this.users.find(u => u.username.toLowerCase() === trimmed);

    if (!user) {
      return { success: false, message: 'Invalid username. Please check your credentials.' };
    }
    if (user.status !== 'Active') {
      return { success: false, message: 'This user account is currently disabled. Contact your Administrator.' };
    }
    if (user.password !== password) {
      return { success: false, message: 'Incorrect password. Please try again.' };
    }

    this.currentUser = user;
    localStorage.setItem('smartfeeder_session', JSON.stringify({
      id: user.id,
      username: user.username,
      name: user.name,
      role: user.role
    }));

    return { success: true, user };
  },

  logout() {
    this.currentUser = null;
    localStorage.removeItem('smartfeeder_session');
  },

  isAdmin() {
    return this.currentUser && this.currentUser.role === 'Administrator';
  },

  // User Management Methods
  addUser(userData) {
    if (!this.isAdmin()) throw new Error('Unauthorized');
    const existing = this.users.find(u => u.username.toLowerCase() === userData.username.trim().toLowerCase());
    if (existing) {
      return { success: false, message: 'Username already exists' };
    }

    const newUser = {
      id: 'usr-' + Date.now(),
      username: userData.username.trim(),
      password: userData.password,
      name: userData.name || userData.username,
      role: userData.role || 'Operator',
      status: userData.status || 'Active',
      created_at: new Date().toISOString().replace('T', ' ').substring(0, 19)
    };

    this.users.push(newUser);
    this.saveUsers();
    return { success: true, user: newUser };
  },

  updateUser(id, updates) {
    if (!this.isAdmin()) throw new Error('Unauthorized');
    const user = this.users.find(u => u.id === id);
    if (!user) return { success: false, message: 'User not found' };

    if (updates.name) user.name = updates.name.trim();
    if (updates.role) user.role = updates.role;
    if (updates.status) {
      // Prevent disabling self if active admin
      if (user.username === this.currentUser.username && updates.status !== 'Active') {
        return { success: false, message: 'Cannot disable currently logged in Administrator.' };
      }
      user.status = updates.status;
    }
    if (updates.password) user.password = updates.password;

    this.saveUsers();
    return { success: true, user };
  },

  changePassword(id, newPassword) {
    const user = this.users.find(u => u.id === id);
    if (!user) return { success: false, message: 'User not found' };
    if (!newPassword || newPassword.length < 4) {
      return { success: false, message: 'Password must be at least 4 characters long.' };
    }
    user.password = newPassword;
    this.saveUsers();
    return { success: true };
  },

  toggleUserStatus(id) {
    if (!this.isAdmin()) throw new Error('Unauthorized');
    const user = this.users.find(u => u.id === id);
    if (!user) return { success: false, message: 'User not found' };
    if (user.username === this.currentUser.username) {
      return { success: false, message: 'Cannot disable the active Administrator.' };
    }

    user.status = user.status === 'Active' ? 'Disabled' : 'Active';
    this.saveUsers();
    return { success: true, user };
  },

  deleteUser(id) {
    if (!this.isAdmin()) throw new Error('Unauthorized');
    const user = this.users.find(u => u.id === id);
    if (!user) return { success: false, message: 'User not found' };
    if (user.username === this.currentUser.username) {
      return { success: false, message: 'Cannot delete the active logged in Administrator.' };
    }

    this.users = this.users.filter(u => u.id !== id);
    this.saveUsers();
    return { success: true };
  }
};
