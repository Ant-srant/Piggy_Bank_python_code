const express = require('express');
const router = express.Router();
const { getUserAccounts, transferFunds, createUserAccount, bindRFID, registerRFID } = require('../controllers/accountController');

// Get user accounts by user_id
router.get('/user/:userId', getUserAccounts);

// Transfer funds
router.post('/transfer', transferFunds);

// Creating an account for a user
router.post('/create', createUserAccount);

router.post('/bind-rfid', bindRFID);

router.post('/register-rfid', registerRFID);

module.exports = router;
