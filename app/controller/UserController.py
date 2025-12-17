from app.model.user import Users
from app import response, app


from flask import request
from app import db


def index():
    try:
        users = Users.query.all()
        data = transform(users)
        return response.ok(data, "")
    except Exception as e:
        print(e)

def transform(users):
    array = []
    for i in users:
        array.append({
            'id' : i.id,
            'name' : i.name,
            'email' : i.email
        })
    return array


# def show(id):
#     try:
#         Users = Users.query.filter_by(id=id).first()
#         if not Users:
#             return response.badRequest([], "Data tidak ditemukan")

#         data = singleTransform(Users)
#         return response.ok(data, "")
#     except Exception as e:
#         print(e)



def show(id):
    try:
        user = Users.query.filter_by(id=id).first()

        if not user:
            return response.badRequest([], "Data tidak ditemukan")

        data = singleTransform(user)
        return response.ok(data, "")

    except Exception as e:
        return response.badRequest([], str(e))



def singleTransform(Users):
    data = {
        'id' : Users.id,
        'name' : Users.name,
        'email' : Users.email
    }
    return data


def store():
    try:
        name = request.json['name']
        email = request.json['email']
        password = request.json['password']


        users = Users(name=name, email=email)
        users.setPassword(password)
        db.session.add(users)
        db.session.commit()

        return response.ok('', "Successfully Created data")
    except Exception as e:
        print(e)

def update(id):
    try:
        name = request.json['name']
        email = request.json['email']
        password = request.json['password']

        users = Users.query.filter_by(id=id).first()
        users.name = name
        users.email = email
        users.setPassword(password)
        db.session.commit()

        return response.ok('', "Successfully Updated data")
    except Exception as e:
        print(e)

def delete(id):
    try:
        users = Users.query.filter_by(id=id).first()
        if not users:
            return response.badRequest([], "Emty...")
            
        db.session.delete(users)
        db.session.commit()

        return response.ok('', "Successfully Deleted data")
    except Exception as e:
        print(e)