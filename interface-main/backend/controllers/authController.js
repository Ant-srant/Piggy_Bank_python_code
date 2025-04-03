const createConnection = require('../database');

// Registration 
exports.register = async (req, res) => {
  const { firstName, lastName, email, password } = req.body;
  if (!firstName || !lastName || !email || !password) {
    return res.status(400).json({ error: 'All fields are required.' });
  }

  try {
    const connection = await createConnection();
    await connection.beginTransaction();

    // Check if the user exists by email
    const [existing] = await connection.execute(
      'SELECT user_id FROM users WHERE email = ?',
      [email]
    );
    if (existing.length > 0) {
      await connection.end();
      return res.status(409).json({ error: 'A user with this email already exists.' });
    }

    // Creating a new user
    const [result] = await connection.execute(
      'INSERT INTO users (first_name, last_name, email, password) VALUES (?, ?, ?, ?)',
      [firstName, lastName, email, password]
    );
    // console('[register] New user created. ID:', result.insertId);

    await connection.commit();
    await connection.end();

    return res.status(201).json({
      message: 'User registered successfully',
      userId: result.insertId,
    });
  } catch (error) {
    console.error('[register] Error during registration:', error);
    return res.status(500).json({ error: 'Server error' });
  }
};

// Login
exports.login = async (req, res) => {
  const { email, password } = req.body;
  if (!email || !password) {
    return res.status(400).json({ error: 'Email and password are required.' });
  }

  try {
    const connection = await createConnection();
    const [rows] = await connection.execute(
      'SELECT * FROM users WHERE email = ?',
      [email]
    );
    await connection.end();

    if (rows.length === 0) {
      return res.status(401).json({ error: 'Invalid credentials.' });
    }

    const user = rows[0];
    if (user.password !== password) {
      return res.status(401).json({ error: 'Invalid credentials.' });
    }

    return res.json({
      message: 'Login successful',
      token: 'fake-jwt-token',
      user,
    });
  } catch (error) {
    console.error('[login] Error during login:', error);
    return res.status(500).json({ error: 'Server error' });
  }
};
