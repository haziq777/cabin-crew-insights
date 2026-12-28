Attribute VB_Name = "RefreshExceptions"
' Not tested in Excel.
' Save the workbook in the same folder as exceptions.csv, then run RefreshExceptions.
Option Explicit

Public Sub RefreshExceptions()
    Dim path As String, textLine As String, fields() As String
    Dim ws As Worksheet, fileNo As Integer, rowNo As Long, col As Long

    path = ThisWorkbook.path & Application.PathSeparator & "exceptions.csv"
    If Dir(path) = "" Then
        MsgBox "Cannot find " & path, vbExclamation
        Exit Sub
    End If

    On Error Resume Next
    Set ws = ThisWorkbook.Worksheets("Exceptions")
    On Error GoTo 0
    If ws Is Nothing Then
        Set ws = ThisWorkbook.Worksheets.Add
        ws.Name = "Exceptions"
    End If
    ws.Cells.Clear
    ws.Columns(1).NumberFormat = "@"    ' keep 2026-11 as text

    fileNo = FreeFile
    Open path For Input As #fileNo
    Do While Not EOF(fileNo)
        Line Input #fileNo, textLine
        If Len(textLine) > 0 Then
            rowNo = rowNo + 1
            fields = Split(textLine, ",")
            For col = 0 To UBound(fields)
                If rowNo > 1 And col >= 3 Then
                    ws.Cells(rowNo, col + 1).Value = Val(fields(col))
                Else
                    ws.Cells(rowNo, col + 1).Value = fields(col)
                End If
            Next col
        End If
    Loop
    Close #fileNo

    ws.Rows(1).Font.Bold = True
    ws.Range("D:E").NumberFormat = "0.0%"
    ws.Columns("A:F").AutoFit
    MsgBox (rowNo - 1) & " exception rows loaded.", vbInformation
End Sub
