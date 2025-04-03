import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';

function Dashboard() {
  const [accounts, setAccounts] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [error, setError] = useState(null);

  const [showTransferModal, setShowTransferModal] = useState(false);
  const [sourceAccount, setSourceAccount] = useState('');
  const [destinationAccount, setDestinationAccount] = useState('');
  const [transferAmount, setTransferAmount] = useState('');

  const [showCreateAccountModal, setShowCreateAccountModal] = useState(false);
  const [newAccountName, setNewAccountName] = useState('');

  const [showBindRFIDModal, setShowBindRFIDModal] = useState(false);
  const [selectedAccount, setSelectedAccount] = useState(null);
  const [tempCode, setTempCode] = useState('');

  const navigate = useNavigate();

  const [user] = useState(() => {
    const storedUser = localStorage.getItem('user');
    return storedUser ? JSON.parse(storedUser) : null;
  });
  const [token] = useState(() => localStorage.getItem('token'));

  const fetchData = useCallback(async () => {
    try {
      if (!user?.user_id) return;
      const resAcc = await fetch(`http://localhost:3001/api/accounts/user/${user.user_id}`);
      if (!resAcc.ok) throw new Error(`Accounts request failed with status ${resAcc.status}`);
      const dataAcc = await resAcc.json();
      setAccounts(dataAcc);

      const resTx = await fetch(`http://localhost:3001/api/transactions/user/${user.user_id}`);
      if (!resTx.ok) throw new Error(`Transactions request failed with status ${resTx.status}`);
      const dataTx = await resTx.json();
      setTransactions(dataTx);
    } catch (err) {
      setError('Failed to load data');
    }
  }, [user?.user_id]);

  useEffect(() => {
    if (!user || !token) {
      navigate('/auth');
      return;
    }
    fetchData();
  }, [navigate, token, user, fetchData]);

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    navigate('/auth');
  };

  const getAmountColor = (typeName) => {
    if (typeName === 'deposit') return 'green';
    if (typeName === 'withdraw' || typeName === 'transfer') return 'red';
    return 'black';
  };

  const openTransferModal = () => {
    setSourceAccount('');
    setDestinationAccount('');
    setTransferAmount('');
    setShowTransferModal(true);
  };

  const closeTransferModal = () => {
    setShowTransferModal(false);
  };

  const handleTransfer = async (e) => {
    e.preventDefault();
    try {
      const res = await fetch('http://localhost:3001/api/accounts/transfer', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sourceAccountId: sourceAccount,
          destinationAccountId: destinationAccount,
          amount: parseFloat(transferAmount),
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Failed to transfer');
      closeTransferModal();
      await fetchData();
    } catch (err) {
      alert(err.message);
    }
  };

  const openCreateAccountModal = () => {
    setNewAccountName('');
    setShowCreateAccountModal(true);
  };

  const closeCreateAccountModal = () => {
    setShowCreateAccountModal(false);
  };

  const handleCreateAccount = async (e) => {
    e.preventDefault();
    try {
      const res = await fetch('http://localhost:3001/api/accounts/create', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          userId: user.user_id,
          accountName: newAccountName || null,
          currencyId: 1
        }),
      });
      if (!res.ok) throw new Error('Error creating account');
      closeCreateAccountModal();
      await fetchData();
    } catch (err) {
      alert(err.message);
    }
  };

  const openBindRFIDModal = (account) => {
    setSelectedAccount(account);
    setTempCode('');
    setShowBindRFIDModal(true);
  };

  const closeBindRFIDModal = () => {
    setShowBindRFIDModal(false);
    setSelectedAccount(null);
  };

  const handleBindRFID = async (e) => {
    e.preventDefault();
    try {
      const res = await fetch('http://localhost:3001/api/accounts/bind-rfid', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          accountId: selectedAccount.account_id,
          tempCode: tempCode,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Failed to bind RFID');
      closeBindRFIDModal();
      await fetchData();
    } catch (err) {
      alert(err.message);
    }
  };

  return (
    <div className="container mt-4">
      <div className="d-flex justify-content-between align-items-center mb-4">
        <h2>Dashboard</h2>
        <button className="btn btn-secondary" onClick={handleLogout}>Logout</button>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      <div className="row">
        {/* Accounts List */}
        <div className="col-md-6">
          <h4>Your Accounts</h4>
          {accounts.length === 0 ? (
            <p>No accounts found.</p>
          ) : (
            <ul className="list-group">
              {accounts.map((acc) => (
                <li key={acc.account_id} className="list-group-item">
                  <strong>{acc.account_name}</strong> (ID: {acc.account_id})<br />
                  Balance: {acc.balance} {acc.currency_code || ''}<br />
                  Created at: {new Date(acc.created_at).toLocaleString()}<br />
                  {(!acc.user_rfid || acc.user_rfid === '') && (
                    <button 
                      className="btn btn-sm btn-warning mt-2" 
                      onClick={() => openBindRFIDModal(acc)}
                    >
                      Bind RFID
                    </button>
                  )}
                  {acc.user_rfid && <div>RFID: {acc.user_rfid}</div>}
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Transactions List */}
        <div className="col-md-6">
          <h4>All Transactions</h4>
          {transactions.length === 0 ? (
            <p>No transactions found.</p>
          ) : (
            <ul className="list-group">
              {transactions.map((tx) => {
                const color = getAmountColor(tx.transaction_type_name);
                const keyId = tx.transaction_id; 
                let title = '';
                if (tx.transaction_type_name === 'transfer') {
                  title = `Transfer from "${tx.source_account_name}" to "${tx.destination_account_name}"`;
                } else if (tx.transaction_type_name === 'deposit') {
                  title = `Deposit to "${tx.destination_account_name}"`;
                } else if (tx.transaction_type_name === 'withdraw') {
                  title = `Withdraw from "${tx.destination_account_name}"`;
                } else {
                  title = tx.transaction_type_name;
                }
                return (
                  <li key={keyId} className="list-group-item">
                    <div style={{ color }}>
                      <strong>{title}</strong>
                      {tx.comment ? ` (${tx.comment})` : ''}<br />
                      Amount: {tx.amount} {tx.currency_code || ''}
                    </div>
                    <div style={{ fontSize: '0.9em', color: '#666' }}>
                      Date: {new Date(tx.created_at).toLocaleString()}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      </div>

      <hr />

      <div className="d-flex justify-content-around">
        <button className="btn btn-primary" onClick={() => navigate('/sensors')}>Go to Sensors</button>
        <button className="btn btn-primary" onClick={() => navigate('/profile')}>Profile</button>
        <button className="btn btn-success" onClick={openTransferModal}>Transfer Money</button>
        <button className="btn btn-info" onClick={openCreateAccountModal}>Create Account</button>
      </div>

      {/* Transfer Modal */}
      {showTransferModal && (
        <div
          className="modal"
          style={{
            position: 'fixed', top: 0, left: 0,
            width: '100%', height: '100%',
            backgroundColor: 'rgba(0,0,0,0.5)',
            display: 'flex', alignItems: 'center', justifyContent: 'center'
          }}
        >
          <div className="modal-content p-4 bg-white" style={{ minWidth: '300px', borderRadius: '5px' }}>
            <h4>Transfer Money</h4>
            <form onSubmit={handleTransfer}>
              <div className="mb-3">
                <label>Source Account</label>
                <select className="form-select" value={sourceAccount} onChange={(e) => setSourceAccount(e.target.value)} required>
                  <option value="">-- Select Source --</option>
                  {accounts.map((acc) => (
                    <option key={acc.account_id} value={acc.account_id}>
                      {acc.account_name} (ID: {acc.account_id})
                    </option>
                  ))}
                </select>
              </div>
              <div className="mb-3">
                <label>Destination Account</label>
                <select className="form-select" value={destinationAccount} onChange={(e) => setDestinationAccount(e.target.value)} required>
                  <option value="">-- Select Destination --</option>
                  {accounts.map((acc) => (
                    <option key={acc.account_id} value={acc.account_id}>
                      {acc.account_name} (ID: {acc.account_id})
                    </option>
                  ))}
                </select>
              </div>
              <div className="mb-3">
                <label>Amount</label>
                <input type="number" className="form-control" value={transferAmount} onChange={(e) => setTransferAmount(e.target.value)} required min="0.01" step="0.01" />
              </div>
              <div className="d-flex justify-content-end">
                <button type="button" className="btn btn-secondary me-2" onClick={() => setShowTransferModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Submit Transfer</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Create Account Modal */}
      {showCreateAccountModal && (
        <div
          className="modal"
          style={{
            position: 'fixed', top: 0, left: 0,
            width: '100%', height: '100%',
            backgroundColor: 'rgba(0,0,0,0.5)',
            display: 'flex', alignItems: 'center', justifyContent: 'center'
          }}
        >
          <div className="modal-content p-4 bg-white" style={{ minWidth: '300px', borderRadius: '5px' }}>
            <h4>Create New Account</h4>
            <form onSubmit={handleCreateAccount}>
              <div className="mb-3">
                <label>Account Name</label>
                <input type="text" className="form-control" value={newAccountName} onChange={(e) => setNewAccountName(e.target.value)} placeholder="Optional" />
              </div>
              <div className="d-flex justify-content-end">
                <button type="button" className="btn btn-secondary me-2" onClick={() => setShowCreateAccountModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Create</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Bind RFID Modal */}
      {showBindRFIDModal && selectedAccount && (
        <div
          className="modal"
          style={{
            position: 'fixed', top: 0, left: 0,
            width: '100%', height: '100%',
            backgroundColor: 'rgba(0,0,0,0.5)',
            display: 'flex', alignItems: 'center', justifyContent: 'center'
          }}
        >
          <div className="modal-content p-4 bg-white" style={{ minWidth: '300px', borderRadius: '5px' }}>
            <h4>Bind RFID for "{selectedAccount.account_name}"</h4>
            <form onSubmit={handleBindRFID}>
              <div className="mb-3">
                <label>Temporary Code</label>
                <input type="text" className="form-control" value={tempCode} onChange={(e) => setTempCode(e.target.value)} required />
              </div>
              <div className="d-flex justify-content-end">
                <button type="button" className="btn btn-secondary me-2" onClick={closeBindRFIDModal}>Cancel</button>
                <button type="submit" className="btn btn-primary">Bind RFID</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default Dashboard;
