const express = require('express');
const router = express.Router();
const {
  getAccountDeposits,
  getAccountTransactions,
  getAllUserTransactions
} = require('../controllers/transactionController');

// Receive deposit transactions for a specific account
router.get('/:accountId/deposits', getAccountDeposits);

// Retrieve all cash transactions for a specific account
router.get('/:accountId/transactions', getAccountTransactions);

// Receive all user transactions (combine cash transactions and transfers)
router.get('/user/:userId', getAllUserTransactions);

module.exports = router;
