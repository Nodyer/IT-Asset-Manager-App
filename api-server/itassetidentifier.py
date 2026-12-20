import cv2
import os
import matplotlib.pyplot as plt
import numpy as np
import easyocr
from pyzbar.pyzbar import decode

class TIAssetIdentifier:
    def display_image(self, image, window_name: str, percent=30):
        width = int(image.shape[1] * percent / 100)
        height = int(image.shape[0] * percent / 100)
        img = cv2.resize(image, (width, height), interpolation = cv2.INTER_AREA)
        cv2.imshow(window_name, img)
        cv2.waitKey(0)
        cv2.destroyAllWindows()

    def preprocessing(self, image, percent=30, kernel=(5,5)):
        try:
            width = int(image.shape[1] * percent / 100)
            height = int(image.shape[0] * percent / 100)
            gray = cv2.resize(image, (width, height), interpolation = cv2.INTER_AREA)
            #gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            cl = clahe.apply(gray)
            bfilter = cv2.bilateralFilter(cl,11,17,17)
            edge = cv2.Canny(bfilter, 30, 200)
            #self.display_image(gray, 'Borda')
            return bfilter, edge, gray
        except Exception as error:
            print('Error in preprocessing function!')
            print(f'Error: {error}')
            return None
        
    def find_plate_with_threshold(self, gray):
        blur = cv2.GaussianBlur(gray, (7,7), 0)
        _, thresh = cv2.threshold(blur,127,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
        #self.display_image(thresh, 'threhold')
        return thresh
    
    def find_contours(self, image):
        contours, _ = cv2.findContours(image.copy(), cv2.RETR_TREE, cv2.CHAIN_APPROX_NONE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)[:10]

        location = None

        for c in contours:
            
            epsilon = cv2.arcLength(c, True)

            if epsilon > 300:

                approx = cv2.approxPolyDP(c, 10, True)

                if len(approx) == 4:
                    location = approx
                    break
                
        return location

    def find_plate(self, bfilter, edge, gray):
        try:
            location = self.find_contours(edge)

            # if location is None:
            #     thresh = self.find_plate_with_threshold(gray)
            #     location = self.find_contours(thresh)

            if location is not None:
                mask = np.zeros(gray.shape, np.uint8)
                masked_image = cv2.drawContours(mask, [location], 0, 255, -1)
                masked_image = cv2.bitwise_and(gray, gray, mask=mask)
                #self.display_image(masked_image, 'Imagem mascarada')
                return masked_image
            else:
                print('Plate not found')
                return None

        except Exception as error:
            print('Error in finding plate function!')
            print(f'Error: {error}')
            return None

    def rotate_plate(self, masked_image):
        
        try:
            canny = cv2.Canny(masked_image,200,500,apertureSize = 3)
            lines = cv2.HoughLines(canny,1,np.pi/180,70)
            theta_list = []

            for line in lines:
                _, theta = line[0]
                theta_degrees = np.degrees(theta)

                if (theta_degrees > 85 and theta_degrees < 95) or (theta_degrees > 265 and theta_degrees < 275):
                    theta_list.append(theta)

            theta = sorted(theta_list)[0]
            angle = 360 - (90 - theta*(180/np.pi))
            rotate = cv2.getRotationMatrix2D((masked_image.shape[0]/2,masked_image.shape[1]/2),angle,1)
            rotated_image = cv2.warpAffine(masked_image, rotate, dsize=(masked_image.shape[1],masked_image.shape[0]))
            
            #self.display_image(rotated_image, 'Imagem rotacionada')
            
            return rotated_image
        except Exception as error:
            print('Error in rotating plate function!')
            print(f'Error: {error}')
            return None

    def crop_plate(self, rotated_image):
        try:
            x,y,w,h = cv2.boundingRect(rotated_image)
            cropped_image = rotated_image[y:y+h,x:x+w]

            #self.display_image(cropped_image, 'Imagem cortada')

            return cropped_image
        except Exception as error:
            print('Error in cropping plate function!')
            print(f'Error: {error}')
            return None
        
    def read_barcode(self, cropped_image):
        try:
            barcodes = decode(cropped_image)
            if len(barcodes) == 0:
                print("Could not read barcode.")
                return None, None

            for barcode in barcodes:
                x, y, w, h = barcode.rect
                if w < 2:
                    w = cropped_image.shape[0]//2
                    x = cropped_image.shape[1]//2
                mask = np.zeros(cropped_image.shape, dtype=np.uint8)
                cv2.rectangle(mask, (x, y), (x + w + 2, y + h + 2), 255, -1)
                image_without_barcode = cv2.bitwise_and(cropped_image, cropped_image, mask=cv2.bitwise_not(mask))

                #self.display_image(image_without_barcode, 'ROI sem codigo de barra')
            
                barcode_data = barcode.data.decode("utf-8")
                barcode_type = barcode.type
                
                print("Decoded data: {}, Barcode type: {}".format(barcode_data, barcode_type))
                return barcode_data, image_without_barcode
        
        except Exception as error:
            print('Error in read barcode function!')
            print(f'Error: {error}')
            return None, None
        
    def ocr(self, barcode_data, image_without_barcode):
        try:
            reader = easyocr.Reader(['pt'])
            result = reader.readtext(image_without_barcode)

            text_list = []
    
            for r in result:
                if r[-1] > 0.2:
                    text_list.append(r[-2])

            print("Recognized texts: ", text_list)

            try:
                code = text_list[text_list.index(barcode_data)]
                return code
            except ValueError:
                print("The recognized code does not match the barcode.")
        
        except Exception as error:
            print('Error in OCR function!')
            print(f'Error: {error}')
            return None
         
    def identify_ti_assets(self, image):
        try:
            bfilter, edge, gray = self.preprocessing(image)
            
            if edge is not None:
                masked_image = self.find_plate(bfilter, edge, gray)
                
                if masked_image is not None:
                    rotated_image = self.rotate_plate(masked_image)
                    
                    if rotated_image is not None:
                        cropped_image = self.crop_plate(rotated_image)
                        
                        if cropped_image is not None:
                            barcode_data, image_without_barcode = self.read_barcode(cropped_image)
                            
                            if barcode_data is not None:
                                code = self.ocr(barcode_data, image_without_barcode)
                                
                                if code is not None:
                                    print("IT Asset Code Recognized: ", code)
                                    return code
                                
        except Exception as error:
            print('Error in main function!')
            print(f'Error: {error}')

if __name__ == "__main__":

    dir_path = '/home/nodyer/Área de Trabalho/TG Nodyer/TAG fotos'

    files = os.listdir(dir_path)
    images_list = []

    for file in files:
        img_path = os.path.join(dir_path, file)
        print(img_path)
        source = cv2.imread(img_path)
        images_list.append(source)

    image = images_list[8]
    
    ti_asset_identifier = TIAssetIdentifier()
    ti_asset_identifier.identify_ti_assets(image)