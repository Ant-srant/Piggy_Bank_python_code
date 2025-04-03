const createConnection = require('../database');

// Get user by ID
exports.getUserById = async (req, res) => {
  const userId = req.params.id;
  // // console.log('[getUserById] Fetching user with id:', userId);
  try {
    const connection = await createConnection();
    // console.log('[getUserById] Database connection established.');
    const [rows] = await connection.execute(
      'SELECT * FROM users WHERE user_id = ?',
      [userId]
    );
    // console.log('[getUserById] Retrieved rows:', rows);
    await connection.end();
    if (rows.length === 0) {
      // console.error('[getUserById] User not found.');
      return res.status(404).json({ error: 'User not found.' });
    }
    return res.json(rows[0]);
  } catch (error) {
    // console.error('[getUserById] Error getting user:', error);
    return res.status(500).json({ error: 'Server error' });
  }
};

// Обновление данных пользователя
exports.updateUser = async (req, res) => {
  const userId = req.params.id;
  // console.log('[updateUser] Updating user with id:', userId, 'Data:', req.body);
  const { first_name, last_name } = req.body;
  try {
    const connection = await createConnection();
    // console.log('[updateUser] Database connection established.');
    await connection.execute(
      'UPDATE users SET first_name = ?, last_name = ? WHERE user_id = ?',
      [first_name, last_name, userId]
    );
    // console.log('[updateUser] User updated successfully.');
    await connection.end();
    return res.json({ message: 'User updated successfully' });
  } catch (error) {
    // console.error('[updateUser] Error updating user:', error);
    return res.status(500).json({ error: 'Server error' });
  }
};

