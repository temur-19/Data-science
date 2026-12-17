import pandas as pd
import numpy as np
import random

id = np.array([random.randint(1, 100) for _ in range(100)])
balance = np.random.randint(1000, 10000, size=100)
hududlar = np.array(['Tashkent', 'Samarqand', 'Bukhara'])
hudud = np.array([random.choice(hududlar) for _ in range(100)])


data = pd.DataFrame({'id': id, 'balance': balance, 'hudud': hudud})
data.to_csv('users.csv', index=False)


def get_user_data():
    return data

print(get_user_data())