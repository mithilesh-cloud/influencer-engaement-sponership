from flask import Flask, redirect,render_template,request,session
from requests import post
import sqlite3
import base64
import random

app = Flask(__name__)
app.secret_key = 'surchi'

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

data = sqlite3.connect("database.db", check_same_thread=False)
data.execute("""
             create table if not exists users(
             id INTEGER NOT NULL PRIMARY KEY,
             username TEXT NOT NULL UNIQUE, 
             password TEXT NOT NULL, 
             role TEXT NOT NULL);
             """)
data.execute("""
             create table if not exists ratings(
             id INTEGER NOT NULL,
             rating INTEGER NOT NULL);
             """)
data.execute("""
             create table if not exists doing(
              id INTEGER NOT NULL ,
              campaign_id INTEGER NOT NULL);
             """)
data.execute("""
             create table if not exists campaigns(
              id INTEGER NOT NULL PRIMARY KEY,
              name TEXT NOT NULL,
              hosted_by INTEGER NOT NULL
              );
             """)
data.execute("""
             create table if not exists images(
              id INTEGER NOT NULL PRIMARY KEY,
              image BLOB NOT NULL);
             """)
data.execute("""
             create table if not exists requests(
               from_id INTEGER NOT NULL,
               to_id INTEGER NOT NULL
             );
             """)
cursor = data.cursor()
  


@app.route('/',methods=["GET","POST"])
def index():
  if request.method == "POST":
    try:
      username= request.form["username"]
      password= request.form["password"]
      role = request.form["role"]
      cursor.execute("insert into users(username,password,role) values(?,?,?)",(username,password,role,))
      data.commit()
    except sqlite3.IntegrityError:
      return render_template("index.html",flag=True)
  return render_template("index.html",flag=False)

@app.route('/register_inf',methods=["GET","POST"])
def register_inf():
  return render_template("register_inf.html")

@app.route('/register_spo',methods=["GET","POST"])
def register_spo():
  return render_template("register_spo.html")

@app.route('/dashboard',methods=["GET","POST"])
def dashboard():
  if request.method == "POST":
    id = 0
    username= request.form["username"]
    cursor.execute('SELECT password,role,id FROM users where username = ?',(username,))
    if len(username) > 10:
      username = username[0:9]
      username = username + ".."
    rows = cursor.fetchall()
    for row in rows:   # dont know why isnt it working without loop
      if session['logged_in'] or (row[0] == request.form["password"]):
        session['logged_in'] = True
        id = row[2]
        if row[1] == "admin":
          return render_template("admin_dashboard.html",name=username)
        if row[1] == "influencer":
          cursor.execute('Select AVG(rating) from ratings where id = ?',(row[2],))
          rating_rows =cursor.fetchall()
          avg_rating = 0
          rating = " "
          for rating_row in rating_rows:
            try:
              avg_rating = int(rating_row[0])
              rating = "⭐"*avg_rating
            except TypeError:
              rating = "None"
          cursor.execute('Select image from images where id = ?',(row[2],))
          image_rows =cursor.fetchall()
          encoded_image = []
          for image_row in image_rows:
            image = image_row[0]
            encoded_image = base64.b64encode(image).decode("utf-8")
          if encoded_image == []:
            with open("image.png", 'rb') as image_file:
              binary_data = image_file.read()
              base64_encoded_data = base64.b64encode(binary_data)
              encoded_image = base64_encoded_data.decode('utf-8')
          data=[]
          cursor.execute('Select name from campaigns where id = (select campaign_id from doing where id = ?)',(row[2],))
          data = cursor.fetchall()
          data_requests=[]
          cursor.execute('Select name from campaigns where id = (select from_id from requests where to_id = ?)',(row[2],))
          data_requests =cursor.fetchall()
            
          return render_template("influencer_dashboard.html",name=username,rating=rating,image=encoded_image,id=id,data=data,data_requests = data_requests)
        if row[1] == "sponsor":
          active=[]
          cursor.execute('Select name from campaigns where hosted_by = ? ',(row[2],))
          active = cursor.fetchall()
          requests=[]
          cursor.execute('Select name from campaigns where id = (select from_id from requests where to_id = ?)',(row[2],))
          requests =cursor.fetchall()
            
          return render_template("sponsor_dashboard.html",name=username,id=id,active=active,requests = requests)
  return "<h1>Wrong username or password.</h1>"

@app.route('/upload', methods=['POST'])
def upload():
  if 'file' not in request.files:
    return 'No file part'
    
  file = request.files['file']
    
  if file.filename == '':
    return 'No selected file'
    
  if file and allowed_file(file.filename):
      file_content = file.read()
      cursor.execute('delete from images where id = ?',(request.form['id'],))
      data.commit()
      cursor.execute('insert into images("id","image") values(?,?)',(request.form['id'],file_content,))
      data.commit()
    
  return redirect('/')

@app.route('/campaigns', methods=['POST'])
def campaigns():
  id = request.form["id"]
  name= request.form["name"]
  if request.form['flag'] == "true":
    camp_name = request.form["camp_name"]
    cursor.execute("""
                   insert into campaigns("name","hosted_by")
                   values(?,?);
                   """,(camp_name,id))
    data.commit()
  data_camp=[]
  cursor.execute("select name from campaigns where hosted_by = ?",(id,))
  data_camp = cursor.fetchall()
  return render_template("campaigns.html",id=id,name=name,data=data_camp)


@app.route("/find",methods=['GET'])
def find():
  data=[]
  cursor.execute('SELECT name FROM campaigns')
  column1 = cursor.fetchall()
  cursor.execute('SELECT username FROM users where role = ?',('influencer',))
  column2 = cursor.fetchall()
  for index in range(len(column1)):
      column1[index] = (column1[index][0] + " (campaign)",) + column1[index][1:]
  for index in range(len(column2)):
      column2[index] = (column2[index][0] + " (influencer)",) + column2[index][1:]
  # Combine the columns
  data = column1 + column2

  # Shuffle the combined list
  random.shuffle(data)
  if session['logged_in']:
    return render_template("find.html",data=data)
  else:
    return redirect("/")
  


app.run()

data.close()
