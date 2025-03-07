## Photo Transfer Tool

### 02/28/2025

This program will launch as a Windows Task on PC startup. In other words, after a few one-time steps, this program will set to always run in the background.

When you plug a camera in via USB-C, the program will detect the camera and bring up a prompt for you to enter the first six digits of the sales order number. 
Then it will copy the images and put them in both a local backup folder and in the sales order folder in "Photos". Once they are moved, the program will verify 
the transfer and then begin to delete the images from the SD card on the camera. You will have to acknowledge a prompt on your PC for each image that is being 
deleted. Please be mindful that if the photos are not deleted when someone else (working on another SO) tries to make a transfer, they will get your images in 
addition to their images in their sales order folder.

As always, initial developments are v1.0. Please let me know of any ideas for improving the program by commenting on https://tracker.aerotech.com/browse/PSP-50. 
Or, if the program does not work as expected, please create a "Bug" issue in the Production Support Projects Jira space and tag "Photo Transfer" in the "Components" 
dropdown.

Steps to run the program:
1. log in as mechassy
2. Navigate to O:\Deployed Program Installer
3. Copy "SetupTaskScheduler.bat"
4. Paste it to your desktop.
5. Right-click and "Run As Administrator".
- If you have Admin By Request set up on your PC, you will have to enter your Aerotech email and a description of what you are trying to run. Feel free to describe it as "Batch file to execute a Python program". Within a reasonable amount of time (hopefully), you should get an email saying the request was approved. You may now retry step 5.
The .bat file will make a copy of a .vbs file, activate production-2.0, install some packages, then launch the .vbs script (which is responsible for launching the main program). The .bat file will tell you if it was successful. 