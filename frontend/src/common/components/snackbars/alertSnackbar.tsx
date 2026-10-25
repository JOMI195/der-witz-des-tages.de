import Slide from "@mui/material/Slide";
import Snackbar from "@mui/material/Snackbar";
import MuiAlert, { AlertColor, AlertProps } from "@mui/material/Alert";
import { RootState, useAppDispatch, useAppSelector } from "@/store";
import { UnknownAction } from "redux";


interface AlertSnackbar {
  open: boolean;
  message: string;
  severity: AlertColor;
}

interface IAlertSnackbarProps {
  getSnackbar: (state: RootState) => { alert: AlertSnackbar };
  closeSnackbar: () => UnknownAction;
}

const Alert = (props: AlertProps) => <MuiAlert elevation={6} variant="standard" {...props} />;

const AlertSnackbar = (
  {
    getSnackbar,
    closeSnackbar,
  }: IAlertSnackbarProps
) => {

  const dispatch = useAppDispatch();

  const snackbar: AlertSnackbar = useAppSelector(getSnackbar).alert;

  const handleSnackbarClose = () => {
    dispatch(closeSnackbar());
  };

  return (
    <Snackbar
      anchorOrigin={{ vertical: "bottom", horizontal: "center" }}
      open={snackbar.open}
      autoHideDuration={10000}
      onClose={handleSnackbarClose}
      sx={{ justifySelf: "center" }}
      slots={{
        transition: Slide
      }}
    >
      <Alert
        severity={snackbar.severity}
        onClose={handleSnackbarClose}
        sx={{ width: "100%" }}
      >
        {snackbar.message}
      </Alert>
    </Snackbar>
  );
}

export default AlertSnackbar