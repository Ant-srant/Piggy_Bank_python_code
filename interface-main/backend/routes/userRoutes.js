const express = require('express');
const router = express.Router();
const { getUserById, updateUser, deleteUser } = require('../controllers/userController');

// Получение пользователя по ID
router.get('/:id', getUserById);

// Обновление пользователя
router.put('/:id', updateUser);

module.exports = router;
