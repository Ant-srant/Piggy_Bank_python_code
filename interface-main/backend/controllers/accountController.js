const createConnection = require('../database');

function generateTempCode(length = 6) {
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
  let code = '';
  for (let i = 0; i < length; i++) {
    code += chars.charAt(Math.floor(Math.random() * chars.length));
  }
  return code;
}

// Endpoint to register a scanned RFID by generating a temporary code
exports.registerRFID = async (req, res) => {
  const { rfid } = req.body;
  if (!rfid) return res.status(400).json({ error: 'RFID is required.' });
  
  try {
    const tempCode = generateTempCode();
    const connection = await createConnection();
    await connection.execute(
      'INSERT INTO rfid_bindings_temp (rfid, temp_code) VALUES (?, ?)',
      [rfid, tempCode]
    );
    await connection.end();
    return res.json({ tempCode });
  } catch (error) {
    console.error('[registerRFID] Error:', error);
    return res.status(500).json({ error: 'Server error' });
  }
};

// Endpoint to bind an RFID to an account using a temporary code
exports.bindRFID = async (req, res) => {
  const { accountId, tempCode } = req.body;
  if (!accountId || !tempCode) {
    return res.status(400).json({ error: 'accountId and tempCode are required.' });
  }
  try {
    const connection = await createConnection();
    // Find the most recent temporary binding record with the provided temp code
    const [rows] = await connection.execute(
      'SELECT binding_id, rfid, created_at FROM rfid_bindings_temp WHERE temp_code = ? ORDER BY created_at DESC LIMIT 1',
      [tempCode]
    );
    if (rows.length === 0) {
      await connection.end();
      return res.status(400).json({ error: 'Invalid temporary code.' });
    }
    const bindingId = rows[0].binding_id;
    // Update the account record with the binding id (linking the account to the temp record)
    await connection.execute(
      'UPDATE accounts SET binding_rfid = ? WHERE account_id = ?',
      [bindingId, accountId]
    );
    await connection.end();
    return res.json({ message: 'RFID bound successfully.' });
  } catch (error) {
    console.error('[bindRFID] Error:', error);
    return res.status(500).json({ error: 'Server error' });
  }
};

// Creating an account for a user
exports.createUserAccount = async (req, res) => {
  const { userId, accountName, currencyId } = req.body;
  const name = accountName || 'Account name';
  const cid = currencyId || 1;
  try {
    const connection = await createConnection();
    const [result] = await connection.execute(
      'INSERT INTO accounts (user_id, account_name, currency_id, balance, created_at, user_rfid) VALUES (?, ?, ?, 0, NOW(), NULL)',
      [userId, name, cid]
    );
    await connection.end();
    return res.json({ message: 'Account created', accountId: result.insertId });
  } catch (error) {
    return res.status(500).json({ error: 'Server error' });
  }
};

// Get user accounts by user_id
exports.getUserAccounts = async (req, res) => {
  const userId = req.params.userId;
  // console('[getUserAccounts] Fetching accounts for userId:', userId);
  try {
    const connection = await createConnection();
    // console('[getUserAccounts] Database connection established.');
    const [accounts] = await connection.execute(`
      SELECT a.account_id, a.account_name, a.balance, a.created_at,
             c.currency_code, c.currency_name
      FROM accounts a
      LEFT JOIN currencies c ON a.currency_id = c.currency_id
      WHERE a.user_id = ?
      ORDER BY a.account_id ASC
    `, [userId]);
    // console('[getUserAccounts] Retrieved accounts:', accounts);
    await connection.end();
    return res.json(accounts);
  } catch (error) {
    console.error('[getUserAccounts] Error getting user accounts:', error);
    return res.status(500).json({ error: 'Server error' });
  }
};

exports.transferFunds = async (req, res) => {
  const { sourceAccountId, destinationAccountId, amount } = req.body;
  if (!sourceAccountId || !destinationAccountId || !amount) {
    return res.status(400).json({ error: 'sourceAccountId, destinationAccountId and amount are required.' });
  }

  try {
    const connection = await createConnection();
    await connection.beginTransaction();

    // 1) Get the balance of the original account
    const [sourceRows] = await connection.execute(
      'SELECT balance FROM accounts WHERE account_id = ? FOR UPDATE',
      [sourceAccountId]
    );
    if (sourceRows.length === 0) {
      throw new Error('Source account not found');
    }
    const sourceBalance = parseFloat(sourceRows[0].balance);
    if (sourceBalance < amount) {
      throw new Error('Insufficient funds in source account');
    }

    // 1) Get the balance of the original account
    const [destRows] = await connection.execute(
      'SELECT balance FROM accounts WHERE account_id = ? FOR UPDATE',
      [destinationAccountId]
    );
    if (destRows.length === 0) {
      throw new Error('Destination account not found');
    }
    const destinationBalance = parseFloat(destRows[0].balance);

    // 3) Update balances
    await connection.execute(
      'UPDATE accounts SET balance = ? WHERE account_id = ?',
      [sourceBalance - amount, sourceAccountId]
    );
    await connection.execute(
      'UPDATE accounts SET balance = ? WHERE account_id = ?',
      [destinationBalance + amount, destinationAccountId]
    );

    // 4) Write transfer information to transaction_account 
    const now = new Date();
    const [transferType] = await connection.execute(
      'SELECT transaction_type_id FROM transaction_types WHERE transaction_type_name = "transfer" LIMIT 1'
    );
    if (transferType.length === 0) {
      throw new Error('Transaction type "transfer" not found in DB');
    }
    const transferTypeId = transferType[0].transaction_type_id;

    await connection.execute(
      `INSERT INTO transaction_account 
         (transaction_type_id, source_account_id, destination_account_id, amount, transaction_date, currency_id, comment)
       VALUES (?, ?, ?, ?, ?, ?, ?)`,
      [transferTypeId, sourceAccountId, destinationAccountId, amount, now, 1, 'Transfer initiated']
    );

    await connection.commit();
    await connection.end();

    return res.json({ message: 'Transfer completed successfully' });
  } catch (error) {
    console.error('[transferFunds] Error:', error);
    if (connection) {
      await connection.rollback();
      await connection.end();
    }
    return res.status(500).json({ error: error.message || 'Server error' });
  }
};
