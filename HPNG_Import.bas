Attribute VB_Name = "HPNG_Import"
Option Explicit

Public Sub HPNG_SelectSingleToInputForm()
    Dim fd As FileDialog
    Set fd = Application.FileDialog(msoFileDialogFilePicker)
    With fd
        .Title = "거래처 파일 1개 선택"
        .AllowMultiSelect = False
        .Filters.Clear
        .Filters.Add "지원파일", "*.pdf;*.xls;*.xlsx;*.xlsm;*.csv;*.txt"
        If .Show <> -1 Then Exit Sub
        Application.ScreenUpdating = False
        Application.Calculation = xlCalculationManual
        ImportVendorFileToInputForm CStr(.SelectedItems(1)), False
        Application.Calculation = xlCalculationAutomatic
        Application.CalculateFull
        Application.ScreenUpdating = True
        MsgBox "INPUT_FORM으로 불러오기를 완료했습니다.", vbInformation
    End With
End Sub

Public Sub HPNG_BatchImportToMaster()
    Dim fd As FileDialog, itm As Variant, cnt As Long, failCnt As Long
    Set fd = Application.FileDialog(msoFileDialogFilePicker)
    With fd
        .Title = "일괄처리할 거래처 파일 여러 개 선택"
        .AllowMultiSelect = True
        .Filters.Clear
        .Filters.Add "지원파일", "*.pdf;*.xls;*.xlsx;*.xlsm;*.csv;*.txt"
        If .Show <> -1 Then Exit Sub
        Application.ScreenUpdating = False
        Application.EnableEvents = False
        Application.Calculation = xlCalculationManual
        For Each itm In .SelectedItems
            On Error Resume Next
            ImportVendorFileToInputForm CStr(itm), True
            If Err.Number <> 0 Then
                WriteImportLog CStr(itm), "", 0, "오류", Err.Description
                Err.Clear
                failCnt = failCnt + 1
            Else
                cnt = cnt + 1
            End If
            On Error GoTo 0
        Next itm
        Application.Calculation = xlCalculationAutomatic
        Application.CalculateFull
        Application.EnableEvents = True
        Application.ScreenUpdating = True
        If failCnt > 0 Then
            MsgBox cnt & "개 파일 적재 완료, " & failCnt & "개 파일 오류 발생. IMPORT_LOG를 확인하세요.", vbExclamation
        Else
            MsgBox cnt & "개 파일이 MASTER_DB에 적재되었습니다.", vbInformation
        End If
    End With
End Sub

Public Sub HPNG_LoadHydroReference()
    Dim fd As FileDialog
    Set fd = Application.FileDialog(msoFileDialogFilePicker)
    With fd
        .Title = "수압 기준 파일 선택"
        .AllowMultiSelect = False
        .Filters.Clear
        .Filters.Add "Excel", "*.xls;*.xlsx;*.xlsm"
        If .Show <> -1 Then Exit Sub
        Application.ScreenUpdating = False
        LoadHydroReferenceFromExcel CStr(.SelectedItems(1))
        Application.ScreenUpdating = True
    End With
End Sub

Public Sub HPNG_ClearInputForm()
    Dim ws As Worksheet
    Set ws = ThisWorkbook.Worksheets("INPUT_FORM")
    ws.Range("A10:Q2000").ClearContents
    ws.Range("C2").Value = "AUTO"
    ws.Range("C3:C5").ClearContents
    MsgBox "INPUT_FORM 입력영역을 초기화했습니다.", vbInformation
End Sub

Public Sub HPNG_ClearImportLog()
    Dim ws As Worksheet
    Set ws = ThisWorkbook.Worksheets("IMPORT_LOG")
    ws.Range("A2:F9999").ClearContents
    ws.Range("A2").Value = "매크로 실행 시 기록이 자동으로 삽입됩니다."
End Sub

Private Sub ImportVendorFileToInputForm(ByVal filePath As String, ByVal appendToMaster As Boolean)
    Dim ext As String, importedRows As Long
    ext = LCase$(Mid$(filePath, InStrRev(filePath, ".") + 1))
    ClearInputArea
    With ThisWorkbook.Worksheets("INPUT_FORM")
        .Range("C2").Value = "AUTO"
        .Range("C3").Value = Dir$(filePath)
        .Range("C4").Value = ExtractDateFromText(Dir$(filePath), filePath)
        .Range("C5").Value = IIf(appendToMaster, "매크로 일괄 import", "매크로 단건 import")
    End With
    Select Case ext
        Case "pdf": importedRows = ImportPdfVendorFile(filePath)
        Case "xls", "xlsx", "xlsm", "csv", "txt": importedRows = ImportTabularVendorFile(filePath)
        Case Else: importedRows = 0
    End Select
    Application.CalculateFull
    If appendToMaster And importedRows > 0 Then AppendCurrentAutoStandardizeToMaster
    WriteImportLog filePath, ext, importedRows, IIf(importedRows > 0, "완료", "검출없음"), ""
End Sub

Private Sub ClearInputArea()
    With ThisWorkbook.Worksheets("INPUT_FORM")
        .Range("A10:Q2000").ClearContents
        .Range("C2").Value = "AUTO"
        .Range("C3:C5").ClearContents
    End With
End Sub

Private Function ImportTabularVendorFile(ByVal filePath As String) As Long
    Dim ext As String, srcWb As Workbook, srcWs As Worksheet, ws As Worksheet
    Dim rng As Range, arr As Variant, headerRow As Long, endCol As Long, endRow As Long

    ext = LCase$(Mid$(filePath, InStrRev(filePath, ".") + 1))
    Set ws = ThisWorkbook.Worksheets("INPUT_FORM")

    On Error GoTo EH
    If ext = "csv" Or ext = "txt" Then
        Workbooks.OpenText fileName:=filePath, DataType:=xlDelimited, Comma:=True, Tab:=True
        Set srcWb = ActiveWorkbook
    Else
        Set srcWb = Workbooks.Open(filePath, ReadOnly:=True)
    End If
    On Error GoTo 0

    Set srcWs = srcWb.Worksheets(1)
    Set rng = srcWs.UsedRange
    If rng.Cells.Count <= 1 And IsEmpty(rng.Cells(1, 1).Value) Then
        srcWb.Close SaveChanges:=False
        ImportTabularVendorFile = 0
        Exit Function
    End If
    arr = rng.Value

    If IsLikelyHydroReference(arr) Then
        srcWb.Close SaveChanges:=False
        MsgBox "선택한 파일이 수압 기준 리스트로 보입니다." & vbCrLf & _
               "HPNG_LoadHydroReference 매크로를 사용하세요.", vbExclamation
        ImportTabularVendorFile = 0
        Exit Function
    End If

    headerRow = FindHeaderRow(arr)
    If headerRow = 0 Then headerRow = 1
    endRow = UBound(arr, 1)
    endCol = WorksheetFunction.Min(UBound(arr, 2), 17)

    WriteSubArrayToSheet ws, 10, 1, arr, headerRow, 1, endRow, endCol
    srcWb.Close SaveChanges:=False
    ImportTabularVendorFile = WorksheetFunction.Max(0, endRow - headerRow)
    Exit Function
EH:
    ImportTabularVendorFile = 0
    MsgBox "파일을 열 수 없습니다." & vbCrLf & filePath & vbCrLf & Err.Description, vbExclamation
End Function

Private Function ImportPdfVendorFile(ByVal filePath As String) As Long
    Dim txt As String, rows As Collection, ws As Worksheet, i As Long, rec As Variant
    Set ws = ThisWorkbook.Worksheets("INPUT_FORM")
    txt = ExtractPdfTextWithWord(filePath)
    If Len(txt) = 0 Then
        ImportPdfVendorFile = 0
        Exit Function
    End If
    Set rows = ParseVendorRowsFromText(txt)
    WriteStandardHeader ws
    i = 11
    For Each rec In rows
        ws.Range(ws.Cells(i, 1), ws.Cells(i, 16)).Value = rec
        i = i + 1
    Next rec
    ImportPdfVendorFile = rows.Count
End Function

Private Sub WriteStandardHeader(ByVal ws As Worksheet)
    Dim headers As Variant, i As Long
    headers = Array("차순", "라인", "BLOCK", "UNIT", "PIECE NO", "NO", _
                    "관리번호", "사양", "DIA", "관경", "WEIGHT", _
                    "급수", "조정관", "수압", "RT", "MT")
    ws.Range("A10:P10").ClearContents
    For i = 0 To UBound(headers)
        ws.Cells(10, i + 1).Value = headers(i)
    Next i
End Sub

Private Function ParseVendorRowsFromText(ByVal txt As String) As Collection
    Dim lines() As String, line As Variant, started As Boolean, cleaned As String
    Dim rec As Variant, rows As New Collection

    txt = Replace(txt, vbCrLf, vbLf)
    txt = Replace(txt, vbCr, vbLf)
    lines = Split(txt, vbLf)

    For Each line In lines
        cleaned = CleanLine(CStr(line))
        If Len(cleaned) = 0 Then GoTo nx
        If InStr(cleaned, "차순") > 0 And InStr(cleaned, "PIECE") > 0 Then
            started = True
            GoTo nx
        End If
        If Not started Then GoTo nx
        If ShouldSkipLine(cleaned) Then GoTo nx
        rec = ParseVendorLine(cleaned)
        If IsArray(rec) Then
            If Len(CStr(rec(1, 1))) > 0 Then rows.Add rec
        End If
nx:
    Next line

    Set ParseVendorRowsFromText = rows
End Function

Private Function ParseVendorLine(ByVal line As String) As Variant
    Dim tokens() As String, i As Long, total As Long
    Dim out(1 To 1, 1 To 16) As Variant

    tokens = SplitBySpaces(line)
    total = UBoundSafe(tokens)
    If total < 10 Then Exit Function
    If Not IsNumericLike(tokens(5)) Then Exit Function

    For i = 0 To 10
        out(1, i + 1) = tokens(i)
    Next i

    If total >= 11 Then out(1, 12) = tokens(11)

    If total = 12 Then
        If IsPercentLike(tokens(12)) Then
            out(1, 16) = tokens(12)
        ElseIf StartsWithW(tokens(12)) Then
            out(1, 15) = tokens(12)
        Else
            out(1, 14) = tokens(12)
        End If
    ElseIf total = 13 Then
        out(1, 14) = tokens(12)
        If IsPercentLike(tokens(13)) Then
            out(1, 16) = tokens(13)
        Else
            out(1, 15) = tokens(13)
        End If
    ElseIf total = 14 Then
        out(1, 13) = tokens(12)
        out(1, 14) = tokens(13)
        If IsPercentLike(tokens(14)) Then
            out(1, 16) = tokens(14)
        Else
            out(1, 15) = tokens(14)
        End If
    ElseIf total >= 15 Then
        out(1, 13) = tokens(12)
        out(1, 14) = tokens(13)
        out(1, 15) = tokens(14)
        out(1, 16) = tokens(15)
    End If

    ParseVendorLine = out
End Function

Private Function ShouldSkipLine(ByVal line As String) As Boolean
    If Len(line) = 0 Then ShouldSkipLine = True: Exit Function
    If InStr(line, "PC'S") > 0 Then ShouldSkipLine = True: Exit Function
    If Right$(line, 1) = "개" Then ShouldSkipLine = True: Exit Function
    If line Like "#*" Then ShouldSkipLine = True: Exit Function
    If InStr(line, "PAGE") > 0 Then ShouldSkipLine = True: Exit Function
End Function

Private Function CleanLine(ByVal s As String) As String
    s = Replace(s, vbTab, " ")
    s = Application.WorksheetFunction.Trim(s)
    Do While InStr(s, "  ") > 0
        s = Replace(s, "  ", " ")
    Loop
    CleanLine = s
End Function

Private Function SplitBySpaces(ByVal s As String) As String()
    SplitBySpaces = Split(CleanLine(s), " ")
End Function

Private Function UBoundSafe(arr As Variant) As Long
    On Error GoTo EH
    UBoundSafe = UBound(arr)
    Exit Function
EH:
    UBoundSafe = -1
End Function

Private Function IsNumericLike(ByVal s As String) As Boolean
    Dim t As String
    t = Replace(Replace(Replace(s, ",", ""), "%", ""), "-", "")
    IsNumericLike = IsNumeric(t)
End Function

Private Function IsPercentLike(ByVal s As String) As Boolean
    IsPercentLike = (InStr(1, s, "%") > 0)
End Function

Private Function StartsWithW(ByVal s As String) As Boolean
    StartsWithW = (UCase$(Left$(Trim$(s), 1)) = "W")
End Function

Private Function FindHeaderRow(arr As Variant) As Long
    Dim r As Long, c As Long, hit1 As Boolean, hit2 As Boolean
    On Error Resume Next
    For r = 1 To WorksheetFunction.Min(30, UBound(arr, 1))
        hit1 = False: hit2 = False
        For c = 1 To UBound(arr, 2)
            If InStr(1, CStr(arr(r, c)), "차순") > 0 Then hit1 = True
            If InStr(1, CStr(arr(r, c)), "PIECE") > 0 Then hit2 = True
        Next c
        If hit1 Or hit2 Then
            FindHeaderRow = r
            Exit Function
        End If
    Next r
    On Error GoTo 0
End Function

Private Function IsLikelyHydroReference(arr As Variant) As Boolean
    Dim r As Long, c As Long, hasPressure As Boolean, hasLineHeader As Boolean
    On Error Resume Next
    For r = 1 To WorksheetFunction.Min(10, UBound(arr, 1))
        For c = 1 To UBound(arr, 2)
            If InStr(1, CStr(arr(r, c)), "수압값") > 0 Then hasPressure = True
            If InStr(1, CStr(arr(r, c)), "차순") > 0 Or _
               InStr(1, CStr(arr(r, c)), "PIECE") > 0 Then hasLineHeader = True
        Next c
    Next r
    On Error GoTo 0
    IsLikelyHydroReference = (hasPressure And Not hasLineHeader)
End Function

Private Sub WriteSubArrayToSheet(ByVal ws As Worksheet, ByVal destRow As Long, _
    ByVal destCol As Long, ByVal arr As Variant, ByVal startRow As Long, _
    ByVal startCol As Long, ByVal endRow As Long, ByVal endCol As Long)

    If startRow > endRow Or startCol > endCol Then Exit Sub

    Dim outArr() As Variant, r As Long, c As Long
    ReDim outArr(1 To endRow - startRow + 1, 1 To endCol - startCol + 1)
    For r = startRow To endRow
        For c = startCol To endCol
            outArr(r - startRow + 1, c - startCol + 1) = arr(r, c)
        Next c
    Next r
    ws.Range(ws.Cells(destRow, destCol), _
             ws.Cells(destRow + UBound(outArr, 1) - 1, _
                       destCol + UBound(outArr, 2) - 1)).Value = outArr
End Sub

Private Function ExtractPdfTextWithWord(ByVal pdfPath As String) As String
    Dim wdApp As Object, wdDoc As Object
    On Error GoTo EH
    Set wdApp = CreateObject("Word.Application")
    wdApp.Visible = False
    Set wdDoc = wdApp.Documents.Open( _
        fileName:=pdfPath, ConfirmConversions:=False, _
        ReadOnly:=True, AddToRecentFiles:=False)
    ExtractPdfTextWithWord = wdDoc.Content.Text
    wdDoc.Close SaveChanges:=False
    Set wdDoc = Nothing
    wdApp.Quit SaveChanges:=False
    Set wdApp = Nothing
    Exit Function
EH:
    On Error Resume Next
    If Not wdDoc Is Nothing Then wdDoc.Close SaveChanges:=False
    Set wdDoc = Nothing
    If Not wdApp Is Nothing Then wdApp.Quit SaveChanges:=False
    Set wdApp = Nothing
    On Error GoTo 0
    MsgBox "PDF 자동읽기에 실패했습니다. Word 설치 여부를 확인하세요." & vbCrLf & _
           pdfPath, vbExclamation
    ExtractPdfTextWithWord = ""
End Function

Private Sub AppendCurrentAutoStandardizeToMaster()
    Dim src As Worksheet, dst As Worksheet, lastSrc As Long, r As Long, dstRow As Long
    Set src = ThisWorkbook.Worksheets("AUTO_STANDARDIZE")
    Set dst = ThisWorkbook.Worksheets("MASTER_DB")
    lastSrc = LastDataRow(src, 1)
    If lastSrc < 2 Then Exit Sub
    For r = 2 To lastSrc
        If Len(CStr(src.Cells(r, 1).Value)) > 0 Then
            dstRow = LastDataRow(dst, 1) + 1
            dst.Cells(dstRow, 1).Value = src.Cells(r, 1).Value
            dst.Cells(dstRow, 2).Value = src.Cells(r, 2).Value
            dst.Cells(dstRow, 3).Value = src.Cells(r, 3).Value
            dst.Cells(dstRow, 5).Resize(1, 16).Value = src.Cells(r, 5).Resize(1, 16).Value
            dst.Cells(dstRow, 4).Formula = _
                "=IF(LEFT(P" & dstRow & ",3)=""ABS"",""ABS""," & _
                "IF(LEFT(P" & dstRow & ",3)=""DNV"",""DNV""," & _
                "IF(LEFT(P" & dstRow & ",2)=""NK"",""NK""," & _
                "IF(LEFT(P" & dstRow & ",2)=""LR"",""LR""," & _
                "IF(P" & dstRow & "="""","""",""NUMERIC"")))))"
            dst.Cells(dstRow, 21).Formula = _
                "=IFERROR(XLOOKUP(I" & dstRow & ",HYDRO_REF!$B:$B,HYDRO_REF!$C:$C,""""),"""")"
            dst.Cells(dstRow, 22).Formula = _
                "=IFERROR(XLOOKUP(I" & dstRow & ",HYDRO_REF!$B:$B,HYDRO_REF!$D:$D,""""),"""")"
            dst.Cells(dstRow, 23).Formula = _
                "=IFERROR(XLOOKUP(I" & dstRow & ",HYDRO_REF!$B:$B,HYDRO_REF!$E:$E,""""),"""")"
            dst.Cells(dstRow, 24).Formula = _
                "=IF(R" & dstRow & "=""100%"",""완료""," & _
                "IF(OR(R" & dstRow & "<>"""",S" & dstRow & "<>"""",T" & dstRow & "<>"""")," & _
                """기록있음"",""미기록""))"
            dst.Cells(dstRow, 25).Formula = _
                "=IF(AND(U" & dstRow & "<>"""",R" & dstRow & "<>"""",U" & dstRow & "<>R" & dstRow & ")," & _
                """기준수압 비교필요"","""")"
            dst.Cells(dstRow, 26).Formula = "=1"
        End If
    Next r
End Sub

Private Function LastDataRow(ByVal ws As Worksheet, ByVal colNum As Long) As Long
    LastDataRow = ws.Cells(ws.Rows.Count, colNum).End(xlUp).Row
End Function

Private Sub WriteImportLog(ByVal filePath As String, ByVal ext As String, _
    ByVal importedRows As Long, ByVal statusText As String, ByVal noteText As String)
    Dim ws As Worksheet, r As Long
    Set ws = ThisWorkbook.Worksheets("IMPORT_LOG")
    r = LastDataRow(ws, 1) + 1
    If r < 3 Then r = 3
    ws.Cells(r, 1).Value = Now
    ws.Cells(r, 2).Value = Dir$(filePath)
    ws.Cells(r, 3).Value = ext
    ws.Cells(r, 4).Value = importedRows
    ws.Cells(r, 5).Value = statusText
    ws.Cells(r, 6).Value = noteText
End Sub

Private Sub LoadHydroReferenceFromExcel(ByVal filePath As String)
    Dim srcWb As Workbook, srcWs As Worksheet, arr As Variant, ws As Worksheet
    Dim r As Long, c As Long, headerRow As Long, pieceCol As Long, outRow As Long
    Dim pressureCol As Long, schCol As Long, diaCol As Long, groupLabel As String

    Set ws = ThisWorkbook.Worksheets("HYDRO_REF")
    ws.Range("A2:E5000").ClearContents

    On Error GoTo EH
    Set srcWb = Workbooks.Open(filePath, ReadOnly:=True)
    On Error GoTo 0

    Set srcWs = srcWb.Worksheets(1)
    arr = srcWs.UsedRange.Value

    If UBound(arr, 2) < 4 Then
        srcWb.Close SaveChanges:=False
        MsgBox "수압 기준 파일의 열 수가 부족합니다.", vbExclamation
        Exit Sub
    End If

    outRow = 2

    For c = 2 To UBound(arr, 2) - 2
        headerRow = 0
        For r = 1 To WorksheetFunction.Min(12, UBound(arr, 1))
            If InStr(1, CStr(arr(r, c)), "수압값") > 0 Then
                headerRow = r
                Exit For
            End If
        Next r
        If headerRow > 0 Then
            pieceCol = c - 1
            pressureCol = c
            schCol = c + 1
            diaCol = c + 2
            groupLabel = ""
            For r = headerRow - 1 To 1 Step -1
                If Len(Trim$(CStr(arr(r, pieceCol)))) > 0 Then
                    groupLabel = CStr(arr(r, pieceCol))
                    Exit For
                End If
            Next r
            For r = headerRow + 1 To UBound(arr, 1)
                If Len(Trim$(CStr(arr(r, pieceCol)))) > 0 Then
                    ws.Cells(outRow, 1).Value = groupLabel
                    ws.Cells(outRow, 2).Value = arr(r, pieceCol)
                    ws.Cells(outRow, 3).Value = arr(r, pressureCol)
                    ws.Cells(outRow, 4).Value = arr(r, schCol)
                    ws.Cells(outRow, 5).Value = arr(r, diaCol)
                    outRow = outRow + 1
                End If
            Next r
        End If
    Next c

    srcWb.Close SaveChanges:=False
    WriteImportLog filePath, "hydro-ref", outRow - 2, "완료", "HYDRO_REF 갱신"
    MsgBox "HYDRO_REF를 " & (outRow - 2) & "건 갱신했습니다.", vbInformation
    Exit Sub
EH:
    MsgBox "파일을 열 수 없습니다." & vbCrLf & filePath & vbCrLf & Err.Description, vbExclamation
End Sub

Private Function ExtractDateFromText(ByVal fileName As String, ByVal filePath As String) As Variant
    Dim re As Object, m As Object
    Set re = CreateObject("VBScript.RegExp")
    re.Pattern = "(20\d{2})[.\-/](\d{2})[.\-/](\d{2})"
    re.Global = False
    If re.Test(fileName) Then
        Set m = re.Execute(fileName)(0)
        ExtractDateFromText = DateSerial(CInt(m.SubMatches(0)), CInt(m.SubMatches(1)), CInt(m.SubMatches(2)))
    Else
        ExtractDateFromText = FileDateTime(filePath)
    End If
End Function
