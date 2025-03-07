import os
import time
import shutil
import win32file
import win32api
import wmi
import pythoncom
import win32com.client
import win32com.shell.shell as shell
import win32com.shell.shellcon as shellcon
import subprocess
import tkinter as tk
from tkinter import simpledialog, messagebox
from datetime import datetime
import threading
import logging
from collections import deque
import ctypes
from ctypes import wintypes
import win32security
import ntsecuritycon as con
import pystray
from PIL import Image, ImageDraw
import sys
import socket
import tempfile
import atexit

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename=os.path.join(os.environ['USERPROFILE'], 'camera_import_log.txt'),
    filemode='a'
)

def ensure_single_instance():
    """Ensure only one instance of the script runs"""
    # Create a unique socket name based on the script path
    socket_name = "camera_import_singleton"
    
    try:
        # Try to create and bind a socket
        global singleton_socket
        singleton_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        singleton_socket.bind(('localhost', 12345))
        logging.info("Starting new instance")
        
        # Register cleanup on exit
        atexit.register(lambda: singleton_socket.close())
        return True
    except:
        logging.warning("Another instance is already running")
        #messagebox.showwarning("Already Running", "Camera Import is already running in the background.")
        sys.exit(1)

def find_folder(search_str):
    """Find folder containing the search string in Orders directory"""
    base_path = 'O:/'  # Base path
    try:
        # Use a queue for breadth-first search
        queue = deque([base_path])
        
        while queue:
            current_path = queue.popleft()
            
            try:
                with os.scandir(current_path) as it:
                    for entry in it:
                        if entry.is_dir():  # Check if the entry is a directory
                            # Debugging print to see what folder is being checked
                            # print(f"Checking folder: {entry.path}")
                            
                            # Check if the search string is in the directory name
                            if search_str in entry.name:
                                return entry.path
                            
                            # Add subdirectory to the queue for later checking
                            queue.append(entry.path)
            
            except PermissionError as e:
                print(f"PermissionError accessing {current_path}: {e}")
                continue  # Skip folders that cannot be accessed
            except FileNotFoundError as e:
                print(f"FileNotFoundError: {e}")
                continue  # Skip if a directory is not found
            except Exception as e:
                print(f"An unexpected error occurred at {current_path}: {e}")
                continue  # Catch any other unexpected errors
    
    except Exception as e:
        print(f"An error occurred in the main function: {e}")
    
    return None  # Return None if the folder isn't found

def get_camera_drive():
    """
    Detect Canon camera connected via USB on Windows
    Returns the drive letter if found, None otherwise
    """
    pythoncom.CoInitialize()
    
    try:
        c = wmi.WMI()
        logging.info("Scanning for connected cameras...")
        
        # Try MTP devices first (most modern cameras use this)
        for drive in c.Win32_PnPEntity():
            caption = getattr(drive, 'Caption', '')
            device_id = getattr(drive, 'PNPDeviceID', '')
            
            if caption and "Canon EOS" in caption:
                logging.info(f"Found Canon camera: {caption}")
                
                # Try to find the camera in Windows Explorer path
                import win32com.client
                shell = win32com.client.Dispatch("Shell.Application")
                
                # Get "This PC" folder
                this_pc = shell.NameSpace("::{20D04FE0-3AEA-1069-A2D8-08002B30309D}")
                if this_pc:
                    for item in this_pc.Items():
                        if "Canon EOS R100" in item.Name:
                            # Get the folder object
                            camera_folder = item.GetFolder
                            if camera_folder:
                                # Get the physical path
                                for camera_item in camera_folder.Items():
                                    if camera_item.IsFolder and camera_item.Name == "SD":
                                        path = os.path.join("This PC", "Canon EOS R100", camera_item.Name)
                                        logging.info(f"Found camera at: {path}")
                                        return path
                
                # If that fails, try direct path
                direct_path = os.path.join("This PC", "Canon EOS R100", "SD")
                logging.info(f"Trying direct path: {direct_path}")
                return direct_path

        # Fallback to disk drive detection
        for drive in c.Win32_DiskDrive():
            model = getattr(drive, 'Model', '')
            if model and ("Canon" in model or "Digital Camera" in model):
                logging.info(f"Found camera disk: {model}")
                for partition in c.Win32_DiskDriveToDiskPartition(Antecedent=drive.Path_.Path):
                    for logical_disk in c.Win32_LogicalDiskToPartition(Antecedent=partition.Dependent.Path_.Path):
                        drive_letter = logical_disk.Dependent.DeviceID
                        logging.info(f"Camera drive letter: {drive_letter}")
                        return drive_letter
                
    except Exception as e:
        logging.error(f"Error in camera detection: {e}")
    
    logging.info("No camera detected")
    return None

def copy_files(source_path, destination_path, serial_number, file_types=None):
    """
    Copy files from source path to destination path
    """
    if file_types is None:
        file_types = ['.jpg', '.jpeg', '.cr2', '.cr3', '.mp4', '.mov']
    
    # Create a date-based subfolder with serial number
    today = datetime.now().strftime("%Y-%m-%d")
    backup = os.path.join(os.environ['USERPROFILE'], 'Camera_Backups')
    backup_folder = os.path.join(backup, f"Canon_Import_{today}_{serial_number}")
    
    # Create backup directory with explicit permissions
    try:
        # Create parent backup directory if it doesn't exist
        #if not os.path.exists(backup):
            #os.makedirs(backup)
            # Set full control permissions for the current user
            #username = os.environ.get('USERNAME')
            #domain = os.environ.get('USERDOMAIN')
            #user_sid, domain, type = win32security.LookupAccountName(domain, username)
            
            # Get DACL
            #security_descriptor = win32security.GetFileSecurity(backup, win32security.DACL_SECURITY_INFORMATION)
            #dacl = security_descriptor.GetSecurityDescriptorDacl()
            
            # Add full control for current user
            #dacl.AddAccessAllowedAce(
                #win32security.ACL_REVISION,
                #con.FILE_ALL_ACCESS,
                #user_sid
            #)
            
            # Set the modified DACL
            #security_descriptor.SetSecurityDescriptorDacl(1, dacl, 0)
            #win32security.SetFileSecurity(
                #backup,
                #win32security.DACL_SECURITY_INFORMATION,
                #security_descriptor
            #)
            
        # Create the specific backup folder
        if not os.path.exists(backup_folder):
            os.makedirs(backup_folder)
            # Set same permissions on the subfolder
            security_descriptor = win32security.GetFileSecurity(backup, win32security.DACL_SECURITY_INFORMATION)
            win32security.SetFileSecurity(
                backup_folder,
                win32security.DACL_SECURITY_INFORMATION,
                security_descriptor
            )
            
    except Exception as e:
        error_msg = f"Error setting up backup directory: {e}"
        logging.error(error_msg)
        messagebox.showerror("Directory Error", error_msg)
        return []
    
    network_folder = os.path.join(destination_path, f'Canon_Import_{today}_{serial_number}')
    os.makedirs(network_folder, exist_ok=True)

    logging.info(f"Starting backup to {backup_folder}")
    logging.info(f'Network Destination: {network_folder}')
    copied_files = []
    file_sizes = {}

    try:
        import win32com.client
        shell = win32com.client.Dispatch("Shell.Application")
        
        # Get "This PC" folder
        this_pc = shell.NameSpace("::{20D04FE0-3AEA-1069-A2D8-08002B30309D}")
        if not this_pc:
            logging.error("Failed to get 'This PC' folder")
            return copied_files
            
        # Navigate to camera folder
        camera_found = False
        camera_item = None
        for item in this_pc.Items():
            logging.info(f"Checking item: {item.Name}")
            if "Canon EOS R100" in item.Name:
                camera_item = item
                break
        
        if not camera_item:
            logging.error("Could not find Canon EOS R100 in This PC")
            return copied_files
            
        camera_folder = camera_item.GetFolder
        if not camera_folder:
            logging.error("Could not get camera folder object")
            return copied_files
            
        # Find SD folder
        sd_folder = None
        for item in camera_folder.Items():
            logging.info(f"Looking for SD, found: {item.Name}")
            if item.Name == "SD":
                sd_folder = item.GetFolder
                break
                
        if not sd_folder:
            logging.error("Could not find SD folder")
            return copied_files
            
        # Find DCIM folder
        dcim_folder = None
        for item in sd_folder.Items():
            logging.info(f"Looking for DCIM, found: {item.Name}")
            if item.Name == "DCIM":
                dcim_folder = item.GetFolder
                break
                
        if not dcim_folder:
            logging.error("Could not find DCIM folder")
            return copied_files
            
        # Find 100CANON folder
        canon_folder = None
        for item in dcim_folder.Items():
            logging.info(f"Looking for 100CANON, found: {item.Name}")
            if item.Name == "100CANON":
                canon_folder = item.GetFolder
                camera_found = True
                break
                
        if not canon_folder:
            logging.error("Could not find 100CANON folder")
            return copied_files

        # Create and get temp folder shell namespace
        temp_folder = os.path.join(os.environ['TEMP'], 'camera_import_temp')
        os.makedirs(temp_folder, exist_ok=True)
        temp_shell = shell.NameSpace(temp_folder)
        if not temp_shell:
            logging.error("Could not get shell namespace for temp folder")
            return copied_files

        # Copy files to temp folder first
        for file_item in canon_folder.Items():
            file_name = file_item.Name
            logging.info(f"Found file: {file_name}")
            
            if any(file_name.lower().endswith(ext) for ext in file_types):
                try:
                    temp_shell.CopyHere(file_item, 0)
                    temp_file = os.path.join(temp_folder, file_name)
                    timeout = 30  # seconds
                    while timeout > 0 and not os.path.exists(temp_file):
                        time.sleep(1)
                        timeout -= 1
                    
                    if os.path.exists(temp_file):
                        # Copy to both backup and network locations
                        backup_path = os.path.join(backup_folder, file_name)
                        network_path = os.path.join(network_folder, file_name)
                        
                        shutil.copy2(temp_file, backup_path)
                        shutil.copy2(temp_file, network_path)
                        
                        # Get actual file size after copy
                        file_size = os.path.getsize(temp_file)
                        copied_files.append({
                            'name': file_name,
                            'size': file_size,
                            'backup_path': backup_path,
                            'network_path': network_path
                        })
                        logging.info(f"Copied: {file_name} (Size: {file_size:,} bytes)")
                        os.remove(temp_file)
                    else:
                        logging.error(f"Timeout waiting for file to copy to temp: {file_name}")
                        
                except Exception as copy_error:
                    logging.error(f"Error copying {file_name}: {copy_error}")
        
        # Clean up temp folder
        try:
            shutil.rmtree(temp_folder)
        except Exception as e:
            logging.warning(f"Could not clean up temp folder: {e}")
        
        # Log results
        if copied_files:
            logging.info(f"Successfully copied {len(copied_files)} files")
        else:
            logging.warning("No files were copied")
    
    except Exception as e:
        error_msg = f"Error copying files: {e}"
        logging.error(error_msg)
        messagebox.showerror("Copy Error", error_msg)
    
    return copied_files

def delete_files(file_list, prompt_confirmation=False):
    """
    Delete files from the camera after successful transfer
    
    Args:
        file_list: List of dictionaries containing file information
        prompt_confirmation: Whether to prompt for confirmation before deletion
    
    Returns:
        Number of files successfully deleted
    """
    if not file_list:
        logging.info("No files to delete.")
        return 0
    
    deleted_count = 0
    
    # Get camera path using existing method
    shell_app = win32com.client.Dispatch("Shell.Application")
    this_pc = shell_app.NameSpace("::{20D04FE0-3AEA-1069-A2D8-08002B30309D}")
    if not this_pc:
        logging.error("Failed to get 'This PC' folder for deletion")
        return 0
        
    # Navigate to camera folder
    camera_item = None
    for item in this_pc.Items():
        if "Canon EOS R100" in item.Name:
            camera_item = item
            break
    
    if not camera_item:
        logging.error("Could not find Canon EOS R100 in This PC for deletion")
        return 0
        
    camera_folder = camera_item.GetFolder
    if not camera_folder:
        logging.error("Could not get camera folder object for deletion")
        return 0
        
    # Navigate to the file location
    sd_folder = None
    dcim_folder = None
    canon_folder = None
    
    for item in camera_folder.Items():
        if item.Name == "SD":
            sd_folder = item.GetFolder
            break
            
    if sd_folder:
        for item in sd_folder.Items():
            if item.Name == "DCIM":
                dcim_folder = item.GetFolder
                break
                
    if dcim_folder:
        for item in dcim_folder.Items():
            if item.Name == "100CANON":
                canon_folder = item.GetFolder
                break
    
    if not canon_folder:
        logging.error("Could not navigate to 100CANON folder for deletion")
        return 0
    
    # Process files
    for file_info in file_list:
        try:
            file_name = file_info['name']
            for item in canon_folder.Items():
                if item.Name == file_name:
                    try:
                        logging.info(f"Attempting to delete: {file_name}")
                        
                        # Get the FolderItem object
                        folder_item = canon_folder.ParseName(file_name)
                        if folder_item:
                            try:
                                # Simple delete verb invocation
                                folder_item.InvokeVerb("delete")
                                
                                # Verify deletion
                                still_exists = False
                                for check_item in canon_folder.Items():
                                    if check_item.Name == file_name:
                                        still_exists = True
                                        break
                                
                                if not still_exists:
                                    deleted_count += 1
                                    logging.info(f"Successfully deleted: {file_name}")
                                else:
                                    logging.error(f"File still exists after deletion attempt: {file_name}")
                                    
                            except Exception as delete_error:
                                logging.error(f"Delete operation failed for {file_name}: {delete_error}")
                        else:
                            logging.error(f"Could not get FolderItem for {file_name}")
                            
                    except Exception as e:
                        logging.error(f"Error processing file {file_name}: {e}")
                    break
                    
        except Exception as e:
            logging.error(f"Error processing {file_name}: {e}")
    
    log_msg = f"Deleted {deleted_count} of {len(file_list)} files from camera."
    logging.info(log_msg)
    return deleted_count

def verify_backup(copied_files, destination_path, serial_number):
    """
    Verify that all files have been successfully backed up
    """
    all_verified = True
    today = datetime.now().strftime("%Y-%m-%d")
    
    for file_info in copied_files:
        filename = file_info['name']
        original_size = file_info['size']
        backup_path = file_info['backup_path']
        network_path = file_info['network_path']
        
        # Verify backup copy
        if not os.path.exists(backup_path):
            error_msg = f"WARNING: Backup file not found: {filename}"
            logging.warning(error_msg)
            all_verified = False
        else:
            backup_size = os.path.getsize(backup_path)
            if backup_size != original_size:
                error_msg = f"WARNING: Size mismatch in backup for {filename} (Original: {original_size:,}, Backup: {backup_size:,})"
                logging.warning(error_msg)
                all_verified = False
            else:
                logging.info(f"Verified backup: {filename}")
        
        # Verify network copy
        if not os.path.exists(network_path):
            error_msg = f"WARNING: Network file not found: {filename}"
            logging.warning(error_msg)
            all_verified = False
        else:
            network_size = os.path.getsize(network_path)
            if network_size != original_size:
                error_msg = f"WARNING: Size mismatch in network copy for {filename} (Original: {original_size:,}, Network: {network_size:,})"
                logging.warning(error_msg)
                all_verified = False
            else:
                logging.info(f"Verified network copy: {filename}")
    
    if all_verified:
        logging.info("All files verified successfully")
    else:
        logging.error("Some files failed verification")
    
    return all_verified

def get_serial_number():
    """
    Display a dialog box to collect the camera's serial number
    """
    # Create a root window but keep it hidden
    root = tk.Tk()
    root.withdraw()
    root.focus_force()

    # Show the dialog and get the serial number
    serial_number = simpledialog.askstring(
        "Camera Information", 
        "Please enter the Sales Order number:",
        parent=root
    )
    
    # Destroy the root window
    root.destroy()
    
    # Return a default if user cancelled
    if not serial_number:
        return "UNKNOWN"
    
    return serial_number

def create_system_tray_icon(status_window):
    """Create a system tray icon for the application"""
    # Create a simple square icon
    icon_size = 64
    icon_image = Image.new('RGB', (icon_size, icon_size), 'black')
    draw = ImageDraw.Draw(icon_image)
    draw.rectangle([icon_size//4, icon_size//4, 3*icon_size//4, 3*icon_size//4], fill='white')

    def show_window(icon, item):
        status_window.deiconify()
        status_window.lift()
        status_window.focus_force()

    def quit_window(icon, item):
        icon.stop()
        status_window.quit()

    # Create the icon menu
    menu = (
        pystray.MenuItem("Show", show_window),
        pystray.MenuItem("Quit", quit_window)
    )

    # Create the system tray icon
    icon = pystray.Icon("camera_import", icon_image, "Camera Import", menu)
    return icon

def show_status_window():
    """
    Create a small status window to show the script is running
    """
    status_window = tk.Tk()
    status_window.title("Canon Camera Import")
    status_window.geometry("300x100")
    status_window.resizable(False, False)
    
    status_label = tk.Label(status_window, text="Camera Connected", pady=10)
    status_label.pack()
    
    status_text = tk.Label(status_window, text="", fg="blue")
    status_text.pack()
    
    # Handle window close button
    def on_closing():
        status_window.withdraw()  # Hide the window instead of destroying
        
    status_window.protocol("WM_DELETE_WINDOW", on_closing)
    
    # Hide window initially
    status_window.withdraw()
    
    return status_window, status_text

def monitor_camera_thread(auto_delete, status_window, status_text):
    """Background thread to monitor for camera connection"""
    pythoncom.CoInitialize()
    
    camera_connected = False
    processing_in_progress = False
    last_camera_path = None  # Track the last camera path to detect reconnections
    
    while True:
        try:
            camera_path = get_camera_drive()
            
            # Reset state if camera is disconnected
            if not camera_path:
                if camera_connected:
                    logging.info("Camera disconnected. Waiting for next connection.")
                camera_connected = False
                processing_in_progress = False
                last_camera_path = None
                status_window.withdraw()
                continue
                
            # Only process if this is a new camera connection
            if camera_path and camera_path != last_camera_path and not camera_connected and not processing_in_progress:
                processing_in_progress = True
                camera_connected = True
                last_camera_path = camera_path
                
                try:
                    # Show window when camera is connected
                    status_window.deiconify()
                    status_text.config(text=f"Camera detected at {camera_path}", fg="green")
                    logging.info(f"Canon camera detected at {camera_path}")
                    
                    # Wait a moment for the connection to stabilize
                    time.sleep(2)
                    
                    # Get serial number
                    serial_number = get_serial_number()
                    
                    # If user cancelled serial number input, reset states
                    if serial_number == "UNKNOWN":
                        logging.info("User cancelled serial number input")
                        status_window.withdraw()
                        camera_connected = False
                        processing_in_progress = False
                        last_camera_path = None
                        continue
                    
                    try:
                        o_drive_path = find_folder(serial_number)
                        logging.info(f"Found folder: {o_drive_path}")
                        if not o_drive_path:
                            error_msg = f"Could not find folder for serial: {serial_number}"
                            logging.error(error_msg)
                            status_text.config(text=error_msg, fg="red")
                            messagebox.showerror("Folder Error", f"Could not find folder for camera {serial_number}")
                            status_window.withdraw()
                            camera_connected = False
                            processing_in_progress = False
                            last_camera_path = None
                            continue
                            
                        destination_path = os.path.join(o_drive_path, 'Photos')
                        if not os.path.exists(destination_path):
                            os.makedirs(destination_path, exist_ok=True)

                        # Copy files from camera
                        copied_files = []
                        status_text.config(text="Copying files from camera...")
                        logging.info(f"Attempting to copy files from camera: {camera_path}")
                        copied_files = copy_files(camera_path, destination_path, serial_number)
                        
                        if copied_files:
                            status_text.config(text="Verifying backup...")
                            if verify_backup(copied_files, destination_path, serial_number):
                                status_text.config(text="Backup verification successful!")
                                if auto_delete:
                                    status_text.config(text="Deleting files from camera...")
                                    delete_files(copied_files, False)  # Don't prompt since auto_delete is True
                                status_text.config(text="Import complete!", fg="green")
                                # Keep window visible for 5 seconds after completion
                                status_window.after(5000, status_window.withdraw)
                            else:
                                error_msg = "Backup verification FAILED!"
                                status_text.config(text=error_msg, fg="red")
                                logging.error(error_msg)
                                messagebox.showerror("Verification Error", "Backup verification failed. Files will not be deleted.")
                        else:
                            status_text.config(text="No files to copy", fg="blue")
                            logging.info("No files found to copy")
                            # Keep window visible for 3 seconds when no files found
                            status_window.after(3000, status_window.withdraw)
                    except Exception as e:
                        error_msg = f"Error processing camera: {e}"
                        status_text.config(text=error_msg, fg="red")
                        logging.error(error_msg)
                        messagebox.showerror("Processing Error", error_msg)
                        status_window.withdraw()
                finally:
                    processing_in_progress = False

        except Exception as e:
            error_msg = f"Error in monitor thread: {e}"
            logging.error(error_msg)
            status_window.withdraw()
            camera_connected = False
            processing_in_progress = False
            last_camera_path = None
        
        time.sleep(5)  # Reduced sleep time for more responsive detection

def create_batch_file():
    """This function is no longer needed and should be removed"""
    pass  # Placeholder to indicate function is intentionally empty

def ensure_local_copy():
    """
    Ensure we're running from a writable location by copying to AppData if needed
    Returns True if we need to restart from the local copy
    """
    try:
        # Get the current script path
        current_script = os.path.abspath(sys.argv[0])
        script_dir = os.path.dirname(current_script)
        
        # Try to create a test file to check if directory is writable
        test_file = os.path.join(script_dir, 'test_write.tmp')
        try:
            with open(test_file, 'w') as f:
                f.write('test')
            os.remove(test_file)
            return False  # Location is writable, no need to copy
        except (PermissionError, OSError):
            # Location is not writable, need to copy to AppData
            local_dir = os.path.join(os.environ['APPDATA'], 'CameraImport')
            os.makedirs(local_dir, exist_ok=True)
            
            # Copy the script to the local directory
            local_script = os.path.join(local_dir, 'CameraAutoImport.py')
            if not os.path.exists(local_script) or \
               os.path.getmtime(current_script) > os.path.getmtime(local_script):
                shutil.copy2(current_script, local_script)
            
            # If we're not already running from the local copy, we need to restart
            if os.path.normpath(current_script) != os.path.normpath(local_script):
                return True, local_script
            
            return False
            
    except Exception as e:
        logging.error(f"Error in ensure_local_copy: {e}")
        return False

def main():
    # Ensure only one instance runs
    ensure_single_instance()
    
    # Check if we need to run from a local copy
    should_restart = ensure_local_copy()
    if isinstance(should_restart, tuple):
        should_restart, local_path = should_restart
        if should_restart:
            # Start the local copy and exit this instance
            subprocess.Popen([sys.executable, local_path])
            sys.exit(0)
    
    # Configure whether to auto-delete files after transfer
    AUTO_DELETE = True
    
    # Create status window (initially hidden)
    status_window, status_text = show_status_window()
    
    # Create system tray icon
    icon = create_system_tray_icon(status_window)
    
    # Start monitoring thread
    monitor_thread = threading.Thread(
        target=monitor_camera_thread,
        args=(AUTO_DELETE, status_window, status_text),
        daemon=True
    )
    monitor_thread.start()
    
    # Run the system tray icon in a separate thread
    icon_thread = threading.Thread(target=icon.run, daemon=True)
    icon_thread.start()
    
    # Start the GUI main loop
    try:
        status_window.mainloop()
    finally:
        # Cleanup when the program exits
        if icon_thread.is_alive():
            icon.stop()
        logging.info("Application shutting down")

if __name__ == "__main__":
    main()