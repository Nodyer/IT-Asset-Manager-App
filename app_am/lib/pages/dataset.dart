import 'package:flutter/material.dart';
import 'package:camera/camera.dart';
import 'package:fluttertoast/fluttertoast.dart';
//import 'dart:async';
import 'dart:typed_data';

import 'package:permission_handler/permission_handler.dart';
import 'package:image_gallery_saver/image_gallery_saver.dart';
import 'package:path/path.dart' as path;

class DataSetPage extends StatefulWidget {
  const DataSetPage({super.key});

  @override
  State<DataSetPage> createState() => _DataSetPageState();
}

class _DataSetPageState extends State<DataSetPage> {
  List<CameraDescription> cameras = [];
  CameraController? controller;
  bool _isFlashOn = false;
  Size? size;
  double initialZoom = 1.5; //1.2
  double widthBox = 920;
  double heightBox = 360;
  int frameCounter = 0;
  XFile? image;

  @override
  void initState() {
    super.initState();
    _loadCameras();
  }

  @override
  void dispose() {
    if (controller != null) {
    controller!.dispose();
    }
    super.dispose();
  }

  void showToast(String message) {
      Fluttertoast.showToast(
      msg: message,
      toastLength: Toast.LENGTH_SHORT,
      gravity: ToastGravity.BOTTOM,
      timeInSecForIosWeb: 3,
      backgroundColor: Colors.black,
      textColor: Colors.white,
      fontSize: 16.0,
      webShowClose: false,
    );
  }

  _loadCameras() async {
    try {
      cameras = await availableCameras();
      _startCamera();
    } on CameraException catch (e) {
      debugPrint(e.description);
    }
  }

  _startCamera() {
    if (cameras.isEmpty) {
      debugPrint('Camera not found.');
    } else {
      _previewCamera(cameras[0]);
    }
  }

  _previewCamera(CameraDescription camera) async {
    final CameraController cameraController =
        CameraController(
          camera, ResolutionPreset.max,
          enableAudio: false,
          imageFormatGroup: ImageFormatGroup.yuv420);
    controller = cameraController;

    try {
      await cameraController.initialize();
      if (mounted && controller != null && controller!.value.isInitialized) {
        controller!.setZoomLevel(initialZoom);
        _setFocusAtCenter();
        setState(() {});
      }
    } on CameraException catch (e) {
      debugPrint(e.description);
    }
  }

    void _setFocusAtCenter() {
    final double screenWidth = MediaQuery.of(context).size.width;
    final double screenHeight = MediaQuery.of(context).size.height;

    final double centerX = screenWidth / 2;
    final double centerY = screenHeight / 2;

    // Normalizar as coordenadas para o intervalo [0.0, 1.0]
    final double normalizedX = centerX / screenWidth;
    final double normalizedY = centerY / screenHeight;
    Offset focusOffset = Offset(normalizedX, normalizedY);

    // Configurar o ponto de foco no centro da tela
    controller!.setFocusPoint(focusOffset);
  }

  _cameraPreviewWidget() {
    final CameraController? cameraController = controller;

    if (cameraController == null || !cameraController.value.isInitialized) {
      return const Center(
        child: CircularProgressIndicator()
      );
    } else {
      if (!_isFlashOn && !controller!.value.isStreamingImages) {
      debugPrint('Starting new image stream');
      //controller!.startImageStream(_processImageFromStream);
      }
      return Stack(
        alignment: AlignmentDirectional.bottomCenter,
        children: [
          SizedBox(
              width: size!.width,
              height: size!.height,
              child: FittedBox(
                fit: BoxFit.cover,
                alignment: Alignment.center,
                clipBehavior: Clip.hardEdge,
                child: SizedBox(height: 4000, width: 2252, child: CameraPreview(controller!)),
              ),
          ),
          _buttonCaptureWidget(),
        ],
      );
    }
  }

  _buttonCaptureWidget(){
    return Padding(
      padding: EdgeInsets.only(bottom: 24),
      child: CircleAvatar(
        radius: 32,
        backgroundColor: Colors.black.withOpacity(0.5),
        child: RotatedBox(
          quarterTurns: 1,
          child: IconButton(
            onPressed: tirarFoto,
            icon: Icon(
              Icons.camera_alt,
              color: Colors.white, 
              size: 30
              ),
            ),
        ),
        ),);
  }

  tirarFoto() async {
    final CameraController? cameraController = controller;
    if (cameraController != null && cameraController.value.isInitialized) {
      try {
        XFile file = await cameraController.takePicture();

        // Solicitar permissão
        await requestPermission();

        // Converter XFile para Uint8List
        Uint8List bytes = await file.readAsBytes();

        // Salvar na galeria
        final result = await ImageGallerySaver.saveImage(
          bytes,
          quality: 100,
          name: path.basename(file.path),
        );
        if (result['isSuccess']) {
            print('Imagem salva com sucesso em: ${result['filePath']}');
          } else {
            print('Falha ao salvar a imagem.');
          }
      } on CameraException catch (e) {
        debugPrint(e.description);
      }
    }
  }

  Future<void> requestPermission() async {
  await Permission.storage.request();
}

  @override
  Widget build(BuildContext context) {
    size = MediaQuery.of(context).size;
    return Scaffold(
  body: Center(
    child: Stack(
      children: [
        _cameraPreviewWidget(),
        Center(
          child: Container(
            width: heightBox/2,
            height: widthBox/2,
            decoration: BoxDecoration(
              color: Colors.transparent,
              borderRadius: BorderRadius.circular(15.0),
              border: Border.all(
                color: Colors.black.withOpacity(0.5),
                strokeAlign: BorderSide.strokeAlignOutside,
                width: size!.height,
              ),
            ),
          ),
        ),
        const Column(
          mainAxisAlignment: MainAxisAlignment.center,
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            SizedBox(
              width: 150,
            ),
            RotatedBox(
              quarterTurns: 1,
              child: Text(
                'Posicione a identificação e aguarde o reconhecimento automático',
                style: TextStyle(color: Colors.white),
              ),
            ),
          ],
        ),
        Positioned(
          top: 40,
          right: 10,
          child: RotatedBox(
            quarterTurns: 1,
            child: IconButton(
              icon: const Icon(Icons.arrow_back),
              color: Colors.white,
              onPressed: () => Navigator.popUntil(context, (route) => route.isFirst),
            ),
          ),
        ),
        Positioned(
          bottom: 40,
          right: 10,
          child: RotatedBox(
            quarterTurns: 1,
            child: IconButton(
              icon: _isFlashOn ? const Icon(Icons.flash_off) : const Icon(Icons.flash_on),
              color: Colors.white,
              onPressed: () {
                setState(() {
                  _isFlashOn = !_isFlashOn;
                  if (_isFlashOn) {
                    controller!.setFlashMode(FlashMode.torch); // Ativar o flash
                  } else {
                    controller!.setFlashMode(FlashMode.off); // Desativar o flash
                  }
                });
              },
            ),
          ))
      ],
    ),
  ),
);
}
}