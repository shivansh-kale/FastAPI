from fastapi import FastAPI, Path, HTTPException, Query

from pydantic import BaseModel, Field, computed_field

from typing import List, Dict, Annotated , Optional, Literal

from fastapi.responses import JSONResponse

import json



app = FastAPI()

class Patient(BaseModel):

    id : Annotated[ str, Field(..., description='Enter pateint id', examples=['P001'])]
    name: Annotated[ str, Field(..., description='Enter the name of patient', max_length=50)]

    city: Annotated[ str, Field(..., description='Enter city where patient is living')]
    age: Annotated[int, Field(..., gt=0, le=120 , description='Age of the patient')]

    gender: Annotated[Literal['male', 'female', 'others'], Field(..., description='Gender of the patient')]

    height: Annotated[float, Field(..., gt=0, description= "Height of patient")]
    weight: Annotated[float, Field(..., gt=0, description= 'Wight of the patient')]
    
    
    @computed_field
    @property
    def bmi(self) -> float:
        bmi= round(self.weight / (self.height)**2 , 2)
        return bmi
    
    @computed_field
    @property
    def verdict(self)->str:

        if self.bmi < 18.5:
            return 'Underweight'
        
        elif self.bmi <30 :
            return 'Normal'
        
        else:
            return "Obese"
        
    

class PatientUpdate( BaseModel ):
    name: Annotated [Optional[ str] , Field(default= None)]
    city: Annotated [Optional[str], Field(default= None)]
    age : Annotated[ Optional [int], Field(default= None, gt=0)]
    gender: Annotated[ Optional[Literal['male', 'female','others']], Field(default = None)]
    height: Annotated[Optional[float], Field(default= None, gt =0)]
    weight: Annotated[Optional[float], Field(default= None, gt =0)] 


def load_data() ->Dict:                                   # for importing data from filr 
    with open('patients.json', 'r') as f:
        data = json.load(f)
    return data

def save_data(data):                                # for writting data in file 
    with open('patients.json','w') as f:
        json.dump(data,f)


"""
#    GET:(retrive data)
""" 

@app.get("/")
def hello():
    return {'message':'Patient Management System API'}

@app.get("/about")
def about():
    return {'message': 'A API to manage patient records.'}


# to view all pateint data
@app.get("/view")
def view():
    data =load_data()
    return data


# to view patient data, by susing its patient_id
@app.get("/patient/{patient_id}")
def view_patient( patient_id :str = Path(..., description='ID of the patient in the DB', examples=['P001'])):

    data=load_data()

    if patient_id in data:
        return data[patient_id]
    
    raise HTTPException( status_code= 404, detail= 'patient not found')


@app.get('/sort')
def sort_patients( sort_by: str = Query(..., description ="Sort on the basis of height, weight and bmi"),
                   order_by: str = Query('asc', description = ' sort in ascendinf (asc) or in decending(desc)')):
    
    valid_field= ['height', 'weight', 'bmi']

    if sort_by not in valid_field:
        raise HTTPException(status_code=400 , detail=f"Invalid field select from {valid_field}")
    
    if order_by not in ['asc', 'desc']:
        raise HTTPException(status_code=400, detail=f"Invalid order_by option , use asc or desc")
    
    data = load_data()

    sort_order= True if order_by == 'desc' else False


    sorted_data = sorted( data.values(), key= lambda x:x.get(sort_by, 0), reverse= sort_order)               ######

    return sorted_data



#-------------  POST

@app.post('/create')
def create_paient(patient: Patient):

    data= load_data()


    if patient.id in data:
        raise HTTPException( status_code = 400, detail='Patient already exists')
    
    # saving patient to the DB  , where patient.id is key and RHS is values
    data[patient.id] = patient.model_dump(exclude=['id'])

    # save into json file 
    save_data(data)

    return JSONResponse(status_code= 201, content= {'message': 'patient created successfully'})




# --------- PUT

@app.put('/edit/{patient_id}')
def update_patient( patient_id : str ,patient_update: PatientUpdate):

    data= load_data()

    if patient_id not in data:
        raise HTTPException( status_code=404, detail= "patient not found")
    
    existing_patient_info= data[patient_id]

    update_patient_info = patient_update.model_dump(exclude_unset=True )             # exclude_unset= true , will not consider the feild which are not given(setted) int the patientUpdate
    
    #so update_patient_info ,  is validated data from the pateint_update,  containing only those values sent by the client


    for key, value in update_patient_info.items():
        existing_patient_info[key] = value                 # now this contains the updtaed values , but the computed_feild( bmi)  is not updated yet 
    

    existing_patient_info['id']= patient_id

    #existing_patient_info -> pydantic object -> updated bmi + verdict

    patient_pydantic_obj = Patient(**existing_patient_info)

    #-> pydantic object -> dict
    existing_patient_info = patient_pydantic_obj.model_dump(exclude='id')


    data[patient_id]= existing_patient_info


    save_data(data)

    return JSONResponse( status_code= 200, content = {'message':'Patient Updated'})


#--------- DELETE

@app.delete('/delete/{patient_id}')
def delete_patient( patient_id: str):

    data= load_data()

    if patient_id not in data:
        raise HTTPException(status_code= 404 , detail ='pateint not found')    
    
    del data[patient_id]

    save_data(data)

    return JSONResponse(status_code=200 , content={'message': 'patient deleted'})
    
