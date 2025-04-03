const createConnection = require('../database');

// Getting deposit transactions for a specific account (from transactions_cash)
exports.getAccountDeposits = async (req, res) => {
  const accountId = req.params.accountId;
  // console.log('[getAccountDeposits] Fetching deposits for accountId:', accountId);
  try {
    const connection = await createConnection();
    // console.log('[getAccountDeposits] Database connection established.');
    const [rows] = await connection.execute(`
      SELECT 
        tc.cash_transaction_id,
        tc.destination_account_id,
        tc.comment,
        tc.transaction_date AS created_at,
        tt.transaction_type_name,
        d.value AS amount,
        c.currency_code
      FROM transactions_cash tc
      JOIN transaction_types tt ON tc.transaction_type_id = tt.transaction_type_id
      JOIN denominations d ON tc.denomination_id = d.denomination_id
      JOIN currencies c ON d.currency_id = c.currency_id
      WHERE tc.destination_account_id = ?
        AND tt.transaction_type_name = 'deposit'
      ORDER BY tc.transaction_date DESC
    `, [accountId]);
    // console.log('[getAccountDeposits] Retrieved rows:', rows);
    await connection.end();
    return res.json(rows);
  } catch (error) {
    // console.error('[getAccountDeposits] Error getting deposit transactions:', error);
    return res.status(500).json({ error: 'Server error' });
  }
};

// Get all cash transactions for a specific account (from transactions_cash)
exports.getAccountTransactions = async (req, res) => {
  const accountId = req.params.accountId;
  // console.log('[getAccountTransactions] Fetching cash transactions for accountId:', accountId);
  try {
    const connection = await createConnection();
    // console.log('[getAccountTransactions] Database connection established.');
    const [rows] = await connection.execute(`
      SELECT 
        tc.cash_transaction_id,
        tc.destination_account_id,
        tc.comment,
        tc.transaction_date AS created_at,
        tt.transaction_type_name,
        d.value AS amount,
        c.currency_code
      FROM transactions_cash tc
      JOIN transaction_types tt ON tc.transaction_type_id = tt.transaction_type_id
      JOIN denominations d ON tc.denomination_id = d.denomination_id
      JOIN currencies c ON d.currency_id = c.currency_id
      WHERE tc.destination_account_id = ?
      ORDER BY tc.transaction_date DESC
    `, [accountId]);
    // console.log('[getAccountTransactions] Retrieved rows:', rows);
    await connection.end();
    return res.json(rows);
  } catch (error) {
    // console.error('[getAccountTransactions] Error getting cash transactions:', error);
    return res.status(500).json({ error: 'Server error' });
  }
};

// minute grouping
function groupTransactions(transactions) {
  const map = new Map();
  for (const t of transactions) {
    const d = new Date(t.created_at);
    d.setSeconds(0, 0);
    const key = [
      t.transaction_type_name,
      t.source_account_id,
      t.account_id,
      d.toISOString()
    ].join('-');
    if (!map.has(key)) {
      map.set(key, { ...t, amount: parseFloat(t.amount), created_at: d });
    } else {
      map.get(key).amount += parseFloat(t.amount);
    }
  }
  return Array.from(map.values()).sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
}

// Retrieve all user transactions (combine cash transactions and transfers)
exports.getAllUserTransactions = async (req, res) => {
  const userId = req.params.userId;
  try {
    const connection = await createConnection();

    // 1) Get all user accounts
    const [accounts] = await connection.execute(
      'SELECT account_id, account_name FROM accounts WHERE user_id = ?',
      [userId]
    );
    if (accounts.length === 0) {
      await connection.end();
      return res.json([]);
    }
    const accountIds = accounts.map(acc => acc.account_id);
    const placeholders = accountIds.map(() => '?').join(',');

    // 2) Get transactions from transactions_cash
    const cashQuery = `
      SELECT 
        tc.cash_transaction_id AS transaction_id,
        null AS source_account_id,              
        '' AS source_account_name,              
        tc.destination_account_id AS account_id,
        a.account_name AS destination_account_name,
        tc.comment,
        tc.transaction_date AS created_at,
        tt.transaction_type_name,
        d.value AS amount,
        c.currency_code
      FROM transactions_cash tc
      JOIN transaction_types tt ON tc.transaction_type_id = tt.transaction_type_id
      JOIN denominations d ON tc.denomination_id = d.denomination_id
      JOIN currencies c ON d.currency_id = c.currency_id
      JOIN accounts a ON tc.destination_account_id = a.account_id
      WHERE tc.destination_account_id IN (${placeholders})
    `;
    const [cashTransactions] = await connection.execute(cashQuery, accountIds);

    // 3) Get transactions from transaction_account (transfers between accounts)
    const transferQuery = `
      SELECT 
        ta.transaction_id AS transaction_id,
        ta.source_account_id,
        sa.account_name AS source_account_name,
        ta.destination_account_id AS account_id,
        da.account_name AS destination_account_name,
        ta.comment,
        ta.transaction_date AS created_at,
        tt.transaction_type_name,
        ta.amount,
        c.currency_code
      FROM transaction_account ta
      JOIN transaction_types tt ON ta.transaction_type_id = tt.transaction_type_id
      JOIN currencies c ON ta.currency_id = c.currency_id
      JOIN accounts sa ON ta.source_account_id = sa.account_id
      JOIN accounts da ON ta.destination_account_id = da.account_id
      WHERE ta.destination_account_id IN (${placeholders})
         OR ta.source_account_id IN (${placeholders})
    `;

    const [transferTransactions] = await connection.execute(
      transferQuery, 
      [...accountIds, ...accountIds]
    );

    await connection.end();

    const groupedTransactions = groupTransactions([...cashTransactions, ...transferTransactions]);
    return res.json(groupedTransactions);

  } catch (error) {
    console.error('[getAllUserTransactions] Error:', error);
    return res.status(500).json({ error: 'Server error' });
  }
};