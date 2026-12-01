import numpy as np
import random

data = np.arange(1, 1000)

# print(data)


res = np.sum([i for i in data if i%3==0])
# print(res)
# print(max(data))
# print(np.average(data))
# print(np.zeros((2, 3)))
# print(np.ones(5))
# print(np.full((2, 2), 7))
# print(np.arange(0, 10, 2)) 
# print(np.linspace(0, 1, 5)) 
# print(np.random.default_rng(42).normal(size=(3, 2)))

x = np.random.randint(1, 1000, 100)
# print(x[0])
# print(x[1:4])
# print(x[x>450])

mat = np.arange(12).reshape(3, 4)
# print(mat)
# print(mat[1,:])
# print(mat[:, 2])
# print(mat[:, 1])


matrix = np.random.randint(1, 1000, 100).reshape(10, 10)
print(matrix)