from app import app
from app.controller import UserController

@app.route('/')
@app.route('/index')
def index():
    return "Nihaooo fineshyyttt!"

# @app.route('/users')
# def users():
#     return UserController.index()

@app.route('/users/<id>')
def usersDetail(id):
    print(id)
    return UserController.show(id)

from flask import request
@app.route('/users', methods=['POST', 'GET'])
def Users():
    if request.method == 'GET':
        return UserController.index()
    else:
        return UserController.store()

@app.route('/users/<id>', methods=['GET', 'PUT', 'DELETE'])
def UserDetail(id):
    if request.method == 'GET':
        return UserController.show(id)
    elif request.method == 'PUT':
        return UserController.update(id)
    elif request.method == 'DELETE':
        return UserController.delete(id)