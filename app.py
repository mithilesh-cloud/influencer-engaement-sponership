from flask import Flask, redirect,render_template,request,session
from flask_session import Session
import sqlite3
import base64

app = Flask(__name__)
app.secret_key = 'surchi'
app.config['SESSION_PERMANENT'] = False
app.config['SESSION_TYPE'] = "filesystem"
Session(app)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

data = sqlite3.connect("database.db", check_same_thread=False)
data.execute("""
             create table if not exists users(
             id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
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
              id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
              name TEXT NOT NULL,
              hosted_by INTEGER NOT NULL,
              budget INTEGER NOT NULL
              );
             """)
data.execute("""
             create table if not exists images(
              id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
              image BLOB NOT NULL);
             """)
data.execute("""
             create table if not exists requests(
               from_id INTEGER NOT NULL,
               to_id INTEGER NOT NULL,
               PRIMARY KEY (from_id, to_id) 
             );
             """)
data.execute("""
             create table if not exists camp_requests(
               from_id INTEGER NOT NULL,
               to_id INTEGER NOT NULL,
               PRIMARY KEY (from_id, to_id) 
             );
             """)
data.execute("""
             create table if not exists bios(
              id INTEGER NOT NULL,
              bio TEXT NOT NULL);
             """)
cursor = data.cursor()




@app.route('/',methods=["GET","POST"])
def index():
  if request.method == "POST":
    if 'log_out' in request.form:
      session.clear()
      return redirect("/")
    try:
      username= request.form["username"]
      password= request.form["password"]
      bio = request.form["bio"]
      role = request.form["role"]
      cursor.execute("insert into users(username,password,role) values(?,?,?)",(username,password,role,))
      data.commit()
      cursor.execute("insert into bios(id,bio) values((select id from users where username = ?),?)",(username,bio,))
      data.commit()
      return render_template("index.html",flag=False,flag2=True)
    except sqlite3.IntegrityError:
      return render_template("index.html",flag=True,flag2=False)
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
    if 'log_in' in request.form:
      session.clear()
    id = 0
    username= request.form["username"]
    cursor.execute('SELECT password,role,id FROM users where username = ?',(username,))
    rows = cursor.fetchall()
    if len(username) > 10:
      username = username[0:9]
      username = username + ".."
    for row in rows:  
      id = row[2]# dont know why isnt it working without loop
      if username in session or (row[0] == request.form["password"]):

        session[username] = True
        if 'reject' in request.form:
          camp_id = request.form['reject']
          cursor.execute("delete from requests where from_id = ? and to_id = ? ",(id,camp_id))
          data.commit()
        if 'accept' in request.form:
          camp_id = request.form['accept']
          cursor.execute("insert into doing(id,campaign_id) values(?,?)",(id,camp_id))
          data.commit()
          cursor.execute("delete from requests where from_id = ? and to_id = ? ",(id,camp_id))
          data.commit()
        if 'reject2' in request.form:
          print("yes")
          camp_id = request.form['reject2']
          inf_id = request.form['inf_id']
          cursor.execute("delete from camp_requests where from_id = ? and to_id = ? ",(inf_id,camp_id))
          data.commit()
        if 'accept2' in request.form:
          camp_id = request.form['accept2']
          inf_id = request.form['inf_id']
          cursor.execute("insert into doing(id,campaign_id) values(?,?)",(inf_id,camp_id))
          data.commit()
          cursor.execute("delete from camp_requests where from_id = ? and to_id = ? ",(inf_id,camp_id))
          data.commit()
          
        if 'flag2' in request.form:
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
              
        if 'flag' in request.form:
          if request.form['flag'] == "true":
            camp_name = request.form["camp_name"]
            cursor.execute("""
                          insert into campaigns("name","hosted_by")
                          values(?,?);
                          """,(camp_name,id))
            data.commit()
        if 'edit' in request.form:
          bio_edit = request.form["edit"]
          cursor.execute('delete from bios where id = ?',(row[2],))
          data.commit()
          cursor.execute('insert into bios(id,bio) values (?,?)',(row[2],bio_edit,))
          data.commit()
        
        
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
          data_camp=[]
          cursor.execute('Select name,id from campaigns where id IN (select campaign_id from doing where id = ?)',(row[2],))
          data_camp = cursor.fetchall()
          data_requests=[]
          cursor.execute('Select name,id from campaigns where id = (select from_id from requests where to_id = ?)',(row[2],))
          data_requests =cursor.fetchall()
          bio = "NO BIO"
          cursor.execute('Select bio from bios where id = ?',(row[2],))
          bio = cursor.fetchone()
          try:
            bio=bio[0]
          except TypeError:
            bio = "NO BIO"  
          return render_template("influencer_dashboard.html",name=username,rating=rating,image=encoded_image,id=id,data=data_camp,data_requests = data_requests,bio=bio)
        if row[1] == "sponsor":
          active=[]
          cursor.execute('Select name,id from campaigns where hosted_by = ?  and id in (select campaign_id from doing)',(row[2],))
          active = cursor.fetchall()
          requests=[]
          cursor.execute("""
                          SELECT 
                              u.username,
                              cr.from_id,
                              c.name AS campaign_name,
                              c.id
                          FROM 
                              camp_requests cr
                          JOIN 
                              users u ON cr.from_id = u.id
                          JOIN 
                              campaigns c ON cr.to_id = c.id
                          WHERE 
                              c.hosted_by = ?;

                        """
                         ,(row[2],))
          
          requests =cursor.fetchall()
          return render_template("sponsor_dashboard.html",name=username,id=id,active=active,requests = requests)
  return "<h1>Wrong username or password.</h1>"

@app.route('/campaigns', methods=['POST'])
def campaigns():
  id = request.form["id"]
  name= request.form["name"]
  if 'remove' in request.form:
    camp_id = request.form["camp_id"]
    cursor.execute("delete from campaigns where id =?",(camp_id,))
    data.commit()
    data_camp=[]
    cursor.execute("select name,id from campaigns where hosted_by = ?",(id,))
    data_camp = cursor.fetchall()
    return render_template("campaigns.html",id=id,name=name,data=data_camp)
  if request.form['flag'] == "true":
    camp_name = request.form["camp_name"]
    budget = request.form["budget"]
    cursor.execute("""
                   insert into campaigns("name","hosted_by","budget")
                   values(?,?,?);
                   """,(camp_name,id,budget))
    data.commit()
  data_camp=[]
  cursor.execute("select name,id from campaigns where hosted_by = ?",(id,))
  data_camp = cursor.fetchall()
  return render_template("campaigns.html",id=id,name=name,data=data_camp)


@app.route("/find",methods=['POST'])
def find():
  flag= "-1"
  name = ""
  id = request.form['id']
  data_camp=[]
  if 'request' in request.form:
    name = request.form["username"]
    camp_id = request.form['request']
    try:
      cursor.execute("insert into camp_requests(from_id,to_id) values(?,?)",(id,camp_id))
      data.commit()
      flag="0"
    except sqlite3.IntegrityError:
      flag="1"
    cursor.execute('SELECT name,id FROM campaigns where id NOT IN (select campaign_id from doing)')
    data_camp = cursor.fetchall()
  elif 'flag' in request.form:
    search = request.form["search"]
    name = request.form["name"]
    cursor.execute("select name,id from campaigns where id NOT IN (select campaign_id from doing) and name like ?",('%'+search+'%',))
    data_camp = cursor.fetchall()
  else:
    name=request.form["name"]
    cursor.execute('SELECT name,id FROM campaigns where id NOT IN (select campaign_id from doing)')
    data_camp = cursor.fetchall()
  

  if session[name]:
    return render_template("find.html",data=data_camp,name=name,id=id,flag=flag)
  else:
    return redirect("/")
  
@app.route("/view_camp",methods=['POST'])
def view_camp():
  camp_id = request.form['camp_id']
  username = request.form['username']
  id = request.form['id']
  data_camp=[]
  cursor.execute("select * from campaigns where id = ?",(camp_id,))
  data_camp = cursor.fetchall()
  host_id = data_camp[0][2]
  cursor.execute("select username from users where id = ?",(host_id,))
  host = cursor.fetchall()
  cursor.execute("select username from users where id = (select id from doing where campaign_id = ?)",(camp_id,))
  inf=cursor.fetchall()
  if inf == []:
    inf = [["NOT ASSIGNED YET"]]
  
  return render_template("view_camp.html",data=data_camp,name=username,id=id,host=host,inf=inf)

@app.route("/find_infl",methods=['POST'])
def find_infl():
  flag= "-1"
  name = ""
  id = request.form['id']
  data_camp=[]
  camp_id=request.form['camp_id']
  if 'request' in request.form:
    name = request.form["username"]
    try:
      inf_id =request.form["inf_id"]
      cursor.execute("insert into requests(from_id,to_id) values(?,?)",(camp_id,inf_id))
      data.commit()
      flag="0"
    except sqlite3.IntegrityError:
      flag="1"
    cursor.execute('SELECT username,id FROM users where role = ?',('influencer',))
    data_camp = cursor.fetchall()
  elif 'flag' in request.form:
    search = request.form["search"]
    name = request.form["username"]
    cursor.execute("select username,id from users where username like ? and role = ?",('%'+search+'%','influencer'))
    data_camp = cursor.fetchall()
  else:
    name=request.form["username"]
    cursor.execute('SELECT username,id FROM users where role = ?',('influencer',))
    data_camp = cursor.fetchall()
  

  if session[name]:
    return render_template("find_infl.html",data=data_camp,name=name,id=id,flag=flag,camp_id=camp_id)
  else:
    return redirect("/")


app.run()

data.close()

