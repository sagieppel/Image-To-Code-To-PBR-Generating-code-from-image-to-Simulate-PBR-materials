import os
import json
import shutil
import subprocess
from pathlib import Path
import cv2
import numpy as np
import  OpenRouter_Interface as vlm_interface
import API_KEYS
import time
from run_code import run_code
import re

# Given Input image use LLM that write code to generate PBR material maps based on  the image and render the PBR in random scene
def create_pbr_from_image(image_file,model_name,im_size,outdir,query, RednderPBR=True):

    code_file = outdir + "/generate.py"
    notes_file = outdir + "/notes.txt"

    if not os.path.exists(outdir): os.makedirs(outdir)
    texture=cv2.imread(image_file) # load reference image
    # Resize image
    r=512.0/np.max(texture.shape) # 512
    texture=cv2.resize(texture,(int(r*texture.shape[1]),int(r*texture.shape[0])),interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(outdir+"/origin.jpg",texture)

    #---------Get queries------------------------------------------------
    # queries = {}
    # for fl in os.listdir(query_dir):
    #      if os.path.isfile(os.path.join(query_dir,fl)):
    #          queries[fl]=open(os.path.join(query_dir,fl),"r").read()
    #---------Use openrouter to access LLM and that receice image and Generate code for PBR generation----------------------------------------------------------------------
    print("generating code")
  #  query=queries["pbr_from_image_mechanistic"]#pbr_from_image_1"]
    results=vlm_interface.query_openrouter(
            image=outdir+"/origin.jpg",
            text_query=query,
            model_name=model_name,
            api_key=API_KEYS.openrouter
        )

    if "code" in results:
        with open(code_file,"w") as f:
            f.write(results["code"])
        if "notes" in results:
            with open(notes_file,"w") as f:
                f.write(results["notes"])
    else:
        print("Failed to write code")
        return False
    deterministic=True
    if "deterministic" in results:
        if results["deterministic"]:
            open(outdir+"/deterministic","w").close()
        else:
            open(outdir + "/None_deterministic", "w").close()
            deterministic=False

    if "seamless" in results:
        if results["seamless"]:
            open(outdir+"/seamless","w").close()
        else:
              open(outdir + "/None_seamless", "w").close()

    ##############################Run Code To generate PBR#############################################################
    n = 1
    if deterministic == False: n = 3
    for ii in range(n):
        print("Running code generating pbr")
        pbr_dir = outdir + "/PBR"+str(ii)
        start = time.perf_counter()
        success, message = run_code(code_file, pbr_dir, size=im_size)
        end = time.perf_counter()
        print(f"Run  time: {end - start:.4f} seconds")
        print("Success: ",success)
        print("Message: ",message)
        if not success:
             print("Failed to run code")
             return False
    #################Render PBR in random scene using blender from terminal (not you need to have blender installed for this to work)###############################################################
        if RednderPBR:
                print("rendering pbr")
                project_dir = Path(__file__).resolve().parent
                rendering_parameters={"pbr_path":str(Path(pbr_dir).resolve()), "out_file_name":str(Path(outdir, "render"+str(ii)+".jpg").resolve()), "resolution":(800, 800),
                               "object_dir":None,#str(project_dir / "blender" / "Objects"),
                               "HDRI_DIR":str(project_dir / "blender" / "HDRI_BackGround"),
                               "use_displacement":False, "uv":"camera",
                               "use_subsurface_division":True}
                render_config = Path(outdir, "render_parameters.json").resolve()
                with render_config.open("w", encoding="utf-8") as f:
                    json.dump(rendering_parameters, f, indent=2)

                subprocess.run([
                    "blender", "--background", "--python-exit-code", "1",
                    "--python", str(project_dir / "blender" / "render_pbr_json.py"),
                    "--", str(render_config),
                ], check=True)
                #----------------Render With displacement using blender (from terminal)-------------------------------------------------------------

                project_dir = Path(__file__).resolve().parent
                rendering_parameters={"pbr_path":str(Path(pbr_dir).resolve()), "out_file_name":str(Path(outdir, "render_displacement"+str(ii)+".jpg").resolve()), "resolution":(800, 800),
                               "object_dir":None,#str(project_dir / "blender" / "Objects"),
                               "HDRI_DIR":str(project_dir / "blender" / "HDRI_BackGround"),
                               "use_displacement":True, "uv":"camera",
                               "use_subsurface_division":True}
                render_config = Path(outdir, "render_parameters.json").resolve()
                with render_config.open("w", encoding="utf-8") as f:
                    json.dump(rendering_parameters, f, indent=2)

                subprocess.run([
                    "blender", "--background", "--python-exit-code", "1",
                    "--python", str(project_dir / "blender" / "render_pbr_json.py"),
                    "--", str(render_config),
                ], check=True)
    return True

##########################################################################################
if __name__ == "__main__":
 #===========Input paramers==============================
    query_dir = "queries" # folder with prompts for LLM
    image_dir="textures" # Folder where input images (are located)
    RednderPBR = True # render the PBR into scene (you must have blender installed for this to work)
    im_size = 512 # Size of generated PBR map
    models_to_use= ["google/gemini-4-hydrogen","deepseek/deepseek-v4.1-flash-1017", "minimax/minimax-m4"] # VLM names, of models to used
    output_dir="output" # output dir where generated PBRs and rendered will be saved
    if not os.path.exists(output_dir): os.mkdir(output_dir)

 # Run all models on all images to generate PBR (make sure you have valid openrouter API Key in API_KEYS.py
 #============Run PBR generation================================================================
    #-----------Reading prompts for llm-----------------------------------
    queries = {}
    for fl in os.listdir(query_dir):
         if os.path.isfile(os.path.join(query_dir,fl)):
             queries[fl]=open(os.path.join(query_dir,fl),"r").read()
    #--------------Runing generation loop use all images with all models------------------------------
    for model_name in models_to_use:
        model_dir = output_dir+"/"+re.sub(r'[^a-zA-Z0-9]', '', model_name) # sub output dir where all output from specific model will be saved
        if not os.path.exists(model_dir): os.mkdir(model_dir)
        for imfl in os.listdir(image_dir):
            if not ".jpg" in imfl: continue
            image_file=os.path.join(image_dir,imfl)
            outdir = model_dir+"/"+ re.sub(r'[^a-zA-Z0-9]', '', imfl[:-4]) # Sub output dir where PBR generatee drom specific image will be saved
            if os.path.exists(outdir+"/finished"): continue
            for ii in range(4):
                 print("Running PBR generation for image ",imfl," using model:",model_name, " Try: ", ii)
                 succes = create_pbr_from_image(image_file, model_name, im_size, outdir, query=queries["pbr_from_image_mechanistic"])##pbr_from_image_1"])
                 if succes:
                     open(outdir+"/finished","w").close()
                     print("Generation successful see results in:\n",outdir)
                     break
                 if os.path.exists(outdir): shutil.rmtree(outdir)
                 print(ii,"Generation failed trying again")